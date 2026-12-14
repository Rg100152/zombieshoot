"""Game engine: loop, curses init, frame timing, state."""
import curses
import time
import signal
import sys
import random
import math
import os

from zombieshoot.entities import (make_player, make_enemy, make_bullet, make_pickup,
                              make_explosion, aabb_overlap, dist, ENEMY_STATS)
from zombieshoot.world import World, resolve_move, is_walkable
from zombieshoot.input import InputState, KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT
from zombieshoot.camera import Camera
from zombieshoot.render import RenderBuffer, ColorManager, blit
from zombieshoot.sprites import SpriteLibrary
from zombieshoot.palette import apply_theme, pulse, flash, hp_color
from zombieshoot.ai import bfs_path
from zombieshoot.weapons import WEAPONS, fire_weapon
from zombieshoot.levels import get_level, MAX_LEVEL, act_for_level
from zombieshoot.mapgen import generate_level


class Engine:
    def __init__(self, fps=30, theme="steel", seed=None, no_color=False, debug=False,
                 map_file=None):
        self.fps = fps
        self.dt_target = 1.0 / fps
        self.theme_name = theme
        self.seed = seed if seed is not None else random.randrange(10**9)
        self.no_color = no_color
        self.debug = debug
        self.map_file = map_file
        self.running = True
        self.state = "title"  # title, playing, paused, level_transition, gameover, win
        self.level = 1
        self.score = 0
        self.rng = random.Random(self.seed)
        self.world = None
        self.player = None
        self.enemies = []
        self.bullets = []
        self.pickups = []
        self.explosions = []
        self.effects = []  # muzzle flashes etc
        self.camera = None
        self.input = InputState()
        self.sprites = SpriteLibrary()
        self.color_mgr = None
        self.buf = None
        self.stdscr = None
        self.H = 0
        self.W = 0
        self.view_h = 0
        self.view_w = 0
        self.wave_index = 0
        self.wave_timer = 0.0
        self.level_timer = 0.0
        self.level_complete_timer = 0.0
        self.transition_msg = ""
        self.keys_collected = 0
        self.total_kills = 0
        self.wave = 0  # current wave number (for HUD)
        self.enemies_to_spawn = []  # queue for waves
        self.spawn_queue_timer = 0.0
        self.frame_count = 0
        self.fps_smooth = 0.0
        self.last_frame_time = 0.0
        self.paused = False
        self.game_time = 0.0
        self.highscore = self._load_highscore()

    def _load_highscore(self):
        try:
            import json
            p = os.path.join("saves", "highscore.json")
            if os.path.exists(p):
                with open(p) as f:
                    return json.load(f).get("highscore", 0)
        except Exception:
            pass
        return 0

    def _save_highscore(self):
        try:
            os.makedirs("saves", exist_ok=True)
            import json
            with open(os.path.join("saves", "highscore.json"), "w") as f:
                json.dump({"highscore": max(self.highscore, self.score)}, f)
        except Exception:
            pass

    def _init_curses(self, stdscr):
        self.stdscr = stdscr
        curses.curs_set(0)
        stdscr.nodelay(True)
        stdscr.timeout(0)
        try:
            curses.start_color()
            curses.use_default_colors()
        except Exception:
            pass
        self.color_mgr = ColorManager(stdscr, no_color=self.no_color)
        if self.color_mgr.no_color:
            self.no_color = True
        self.H, self.W = stdscr.getmaxyx()
        self._layout()
        # signal handlers
        signal.signal(signal.SIGINT, lambda s, f: self._quit())
        try:
            signal.signal(signal.SIGTERM, lambda s, f: self._quit())
        except Exception:
            pass

    def _layout(self):
        hud_rows = 3
        self.view_h = max(1, self.H - hud_rows)
        self.view_w = self.W
        if self.buf is None:
            self.buf = RenderBuffer(self.view_h, self.view_w)
        else:
            self.buf.resize(self.view_h, self.view_w)
        if self.camera is None:
            self.camera = Camera(self.view_w, self.view_h)
        else:
            self.camera.resize(self.view_w, self.view_h)

    def _quit(self):
        self.running = False

    def run(self):
        try:
            curses.wrapper(self._loop)
        finally:
            self._save_highscore()

    def _loop(self, stdscr):
        self._init_curses(stdscr)
        last = time.perf_counter()
        while self.running:
            now = time.perf_counter()
            dt = min(now - last, 0.1)
            last = now
            # handle resize
            new_H, new_W = stdscr.getmaxyx()
            if (new_H, new_W) != (self.H, self.W):
                self.H, self.W = new_H, new_W
                self._layout()
            self.input.poll(stdscr)
            if self.input.quit:
                self.running = False
                break
            # pause toggle
            if self.input.pause_toggle:
                if self.state == "playing":
                    self.state = "paused"
                elif self.state == "paused":
                    self.state = "playing"
            if self.state != "paused":
                self._update(dt)
            self._render()
            # fps tracking
            frame_time = time.perf_counter() - now
            if frame_time > 0:
                inst = 1.0 / frame_time
                self.fps_smooth = self.fps_smooth * 0.9 + inst * 0.1
            sleep = self.dt_target - (time.perf_counter() - now)
            if sleep > 0:
                time.sleep(sleep)
        # cleanup done by wrapper

    def _update(self, dt):
        self.game_time += dt
        self._update_level_timer(dt)
        if self.state == "title":
            # nothing
            return
        if self.state == "level_transition":
            self.level_complete_timer -= dt
            if self.level_complete_timer <= 0:
                self._load_level(self.level + 1)
            return
        if self.state == "gameover" or self.state == "win":
            # wait for R or Q
            if self.input.just(ord("r")) or self.input.just(ord("R")):
                if self.state == "gameover":
                    self._load_level(self.level)
                else:
                    self.state = "title"
                    self.level = 1
                    self.score = 0
            return
        if self.state != "playing":
            return

        p = self.player
        ld = get_level(self.level)

        # one_hp modifier
        if ld.get("one_hp"):
            p.max_hp = 1
            if p.hp > 1:
                p.hp = 1

        # movement input
        vx = 0.0
        vy = 0.0
        if any(self.input.down(k) for k in KEY_UP):
            vy -= 1
        if any(self.input.down(k) for k in KEY_DOWN):
            vy += 1
        if any(self.input.down(k) for k in KEY_LEFT):
            vx -= 1
        if any(self.input.down(k) for k in KEY_RIGHT):
            vx += 1
        # normalize
        mag = math.hypot(vx, vy)
        if mag > 0:
            vx /= mag
            vy /= mag
            # facing
            if abs(vx) > abs(vy):
                p.facing = "right" if vx > 0 else "left"
            else:
                p.facing = "down" if vy > 0 else "up"
            p.state = "moving"
        else:
            p.state = "idle"
        # speed
        speed = p.speed
        if p.data.get("speed_boost", 0) > 0:
            speed *= 2
            p.data["speed_boost"] -= dt
        tile = self.world.tile(p.x, p.y)
        if tile == "~":
            speed *= 0.5
        # invuln timer
        if p.data.get("invuln", 0) > 0:
            p.data["invuln"] -= dt
        if p.data.get("flash", 0) > 0:
            p.data["flash"] -= dt
        # reload
        if p.data.get("reloading"):
            p.data["reload_timer"] -= dt
            if p.data["reload_timer"] <= 0:
                p.data["reloading"] = False
                p.data["ammo"] = p.data["max_ammo"]
        # cooldown
        if p.cooldown > 0:
            p.cooldown -= dt
        # shooting
        if (self.input.just(ord(" ")) and p.cooldown <= 0):
            fire_weapon(p, p.data.get("weapon", "shuriken"), self.bullets)
        if self.input.just(ord("r")) or self.input.just(ord("R")):
            if not p.data.get("reloading") and p.data["ammo"] < p.data["max_ammo"]:
                p.data["reloading"] = True
                p.data["reload_timer"] = 1.5
        if self.input.just(ord("e")) or self.input.just(ord("E")):
            self._interact()
        # move
        if mag > 0:
            dx = vx * speed * dt
            dy = vy * speed * dt
            nx, ny = resolve_move(self.world, p.x, p.y, dx, dy, p.radius)
            # entity collision: don't overlap enemies
            for e in self.enemies:
                if e.alive and aabb_overlap(nx, ny, p.radius, e.x, e.y, e.radius):
                    # block
                    nx, ny = p.x, p.y
                    break
            p.x, p.y = nx, ny
        # damage tile
        t = self.world.tile(p.x, p.y)
        if t in ("^", "*") and p.data.get("invuln", 0) <= 0:
            self._damage_player(1)
        if t == "~" and False:
            pass

        # bullets update
        new_bullets = []
        for b in self.bullets:
            b.x += b.vx * dt
            b.y += b.vy * dt
            b.data["life"] -= dt
            # tile collision
            t = self.world.tile(b.x, b.y)
            if not is_walkable(t) or t == "#":
                if b.data.get("aoe", 0) > 0:
                    self._explode(b.x, b.y, b.data["aoe"])
                # explosion small
                self.explosions.append(make_explosion(b.x, b.y, "small", 3))
                continue
            if b.data["life"] <= 0:
                continue
            # hit enemies (if player bullet) or player (if enemy bullet)
            hit = False
            if b.data.get("owner") == "player":
                for e in self.enemies:
                    if e.alive and aabb_overlap(b.x, b.y, b.radius, e.x, e.y, e.radius):
                        e.hp -= b.data.get("damage", 1)
                        e.data["flash"] = 0.1
                        if e.hp <= 0:
                            e.alive = False
                            e.state = "dying"
                            self.score += 10
                            # drop pickup
                            if random.random() < 0.25:
                                kind = random.choice(["health", "ammo", "gem"])
                                self.pickups.append(make_pickup(kind, e.x, e.y))
                            self.explosions.append(make_explosion(e.x, e.y, "small", 3))
                        else:
                            self.explosions.append(make_explosion(b.x, b.y, "small", 2))
                        hit = True
                        # pierce
                        if b.data.get("pierce", 0) > 0:
                            b.data["pierce"] -= 1
                            hit = False
                        if b.data.get("aoe", 0) > 0:
                            self._explode(b.x, b.y, b.data["aoe"])
                        break
                if hit and b.data.get("pierce", 0) <= 0 and b.data.get("aoe", 0) <= 0:
                    if b.data.get("aoe", 0) > 0:
                        pass
                    else:
                        continue
            else:
                # enemy bullet vs player
                if aabb_overlap(b.x, b.y, b.radius, p.x, p.y, p.radius):
                    if p.data.get("invuln", 0) <= 0 and p.data.get("shield", 0) <= 0:
                        self._damage_player(b.data.get("damage", 1))
                    hit = True
            if not hit:
                new_bullets.append(b)
            else:
                # if pierce remains, keep
                if b.data.get("owner") == "player" and b.data.get("pierce", 0) > 0:
                    new_bullets.append(b)
                else:
                    pass
        self.bullets = new_bullets

        # enemies update
        for e in self.enemies:
            if not e.alive:
                continue
            e.data["flash"] = max(0, e.data.get("flash", 0) - dt)
            kind = e.data.get("kind", "zombie")
            # contact damage
            if kind not in ("turret",) and aabb_overlap(e.x, e.y, e.radius, p.x, p.y, p.radius):
                if p.data.get("invuln", 0) <= 0 and p.data.get("shield", 0) <= 0:
                    self._damage_player(1)
                    p.data["invuln"] = 0.5
            # AI
            if kind == "turret":
                self._update_turret(e, dt)
                continue
            if kind in ("butcher", "hydra", "maze_keeper", "machine", "nexus_core", "enforcer"):
                self._update_boss(e, dt, kind)
                continue
            # pathfinding
            e.data["path_timer"] -= dt
            if e.data["path_timer"] <= 0:
                e.data["path_timer"] = 0.25
                path = bfs_path(self.world, (e.x, e.y), (p.x, p.y))
                e.data["path"] = path
            # move toward next node
            path = e.data.get("path", [])
            tx, ty = p.x, p.y
            if path:
                nx, ny = path[0]
                tx, ty = nx + 0.5, ny + 0.5
                if dist(e.x, e.y, tx, ty) < 0.3:
                    path.pop(0)
                    if path:
                        nx, ny = path[0]
                        tx, ty = nx + 0.5, ny + 0.5
            dx = tx - e.x
            dy = ty - e.y
            mag = math.hypot(dx, dy)
            if mag > 0:
                dx /= mag
                dy /= mag
                speed = e.speed
                if kind == "spitter":
                    # ranged: stop if within range
                    if dist(e.x, e.y, p.x, p.y) < 3.5:
                        dx, dy = 0, 0
                nx = e.x + dx * speed * dt
                ny = e.y + dy * speed * dt
                # slide along walls
                nx, ny = resolve_move(self.world, e.x, e.y, nx - e.x, ny - e.y, e.radius)
                # avoid overlapping other enemies
                ok = True
                for o in self.enemies:
                    if o is e or not o.alive:
                        continue
                    if aabb_overlap(nx, ny, e.radius, o.x, o.y, o.radius):
                        ok = False
                        break
                if ok:
                    e.x, e.y = nx, ny
                # facing
                if abs(dx) > abs(dy):
                    e.facing = "right" if dx > 0 else "left"
                else:
                    e.facing = "down" if dy > 0 else "up"
            # spitter shooting
            if kind == "spitter":
                e.data["shoot_cooldown"] -= dt
                if e.data["shoot_cooldown"] <= 0 and dist(e.x, e.y, p.x, p.y) < 6:
                    e.data["shoot_cooldown"] = 1.5
                    dx = p.x - e.x
                    dy = p.y - e.y
                    mag = math.hypot(dx, dy)
                    if mag > 0:
                        dx /= mag; dy /= mag
                        b = make_bullet(e.x, e.y, dx * 10, dy * 10, owner="enemy", damage=1)
                        b.sprite_id = "bullet"
                        self.bullets.append(b)
            # state
            e.state = "walking" if mag > 0 else "idle"
            # flash color state
            if e.data.get("flash", 0) > 0:
                e.state = "damaged"
            # animation frame
            e.frame = int(self.game_time * (e.speed + 1)) % 2

        # remove dead enemies after dying timer
        alive_enemies = []
        for e in self.enemies:
            if e.alive:
                alive_enemies.append(e)
            else:
                # dying: keep for a bit then remove
                if not hasattr(e, "_dying_t"):
                    e._dying_t = 0.3
                e._dying_t -= dt
                if e._dying_t > 0:
                    alive_enemies.append(e)
        self.enemies = alive_enemies

        # pickups collection
        new_pickups = []
        for pk in self.pickups:
            if aabb_overlap(pk.x, pk.y, pk.radius, p.x, p.y, p.radius):
                kind = pk.data.get("kind")
                if kind == "health":
                    p.hp = min(p.max_hp, p.hp + 5)
                elif kind == "ammo":
                    p.data["ammo"] = min(p.data["max_ammo"], p.data["ammo"] + 5)
                elif kind == "key":
                    p.data["keys"] = p.data.get("keys", 0) + 1
                    self.keys_collected += 1
                elif kind == "shield":
                    p.data["shield"] = 3.0
                elif kind == "speed":
                    p.data["speed_boost"] = 5.0
                elif kind == "gem":
                    self.score += 50
                # flash
                p.data["flash"] = 0.1
            else:
                new_pickups.append(pk)
        self.pickups = new_pickups
        if p.data.get("shield", 0) > 0:
            p.data["shield"] -= dt

        # explosions update
        new_exps = []
        for ex in self.explosions:
            ex.data["frame_timer"] += dt
            if ex.data["frame_timer"] >= 0.1:
                ex.data["frame_timer"] = 0
                ex.data["frame_idx"] += 1
            ex.data["life"] -= dt
            if ex.data["life"] > 0:
                new_exps.append(ex)
        self.explosions = new_exps

        # wave spawning logic
        self._handle_waves(dt, ld)
        # process spawn queue
        if self.enemies_to_spawn:
            self.spawn_queue_timer -= dt
            if self.spawn_queue_timer <= 0:
                self.spawn_queue_timer = 0.4
                kind = self.enemies_to_spawn.pop(0)
                self._spawn_one_enemy(kind)

        # check level complete
        self._check_level_complete(ld)

        # camera follow
        self.camera.follow(p.x, p.y, self.world.w, self.world.h)

        # animation frames for player
        p.frame = 0 if (int(self.game_time * 4) % 2 == 0) else 1

    def _handle_waves(self, dt, ld):
        # If level has waves list
        waves = ld.get("waves")
        if waves is None and ld.get("waves_big"):
            waves = [10, 15, 20]
        if waves is None:
            return
        # spawn initial wave
        if self.wave_index == 0 and not self.enemies and not self.enemies_to_spawn and not getattr(self, "_wave_started", False):
            self._wave_started = True
            self._start_wave(waves[0])
            self.wave = 1
        # if all enemies dead and queue empty -> next wave
        if not self.enemies and not self.enemies_to_spawn:
            if self.wave_index < len(waves) - 1:
                # start next
                self.wave_index += 1
                self.wave = self.wave_index + 1
                self._start_wave(waves[self.wave_index])
            else:
                # all waves done
                if not getattr(self, "_waves_done", False):
                    self._waves_done = True
        return

    def _start_wave(self, count):
        # queue spawns
        self.enemies_to_spawn = ["zombie"] * count
        if getattr(self, "_level_ld", None) and self._level_ld.get("chaos"):
            pass
        self.spawn_queue_timer = 0.0

    def _spawn_one_enemy(self, kind):
        # find floor tile >=8 from player
        attempts = 0
        while attempts < 200:
            attempts += 1
            x = self.rng.randrange(1, self.world.w - 1)
            y = self.rng.randrange(1, self.world.h - 1)
            if not is_walkable(self.world.tile(x, y)):
                continue
            if dist(x + 0.5, y + 0.5, self.player.x, self.player.y) < 8:
                continue
            lvl = self.level
            e = make_enemy(kind, x + 0.5, y + 0.5, level=lvl)
            self.enemies.append(e)
            return True
        return False

    def _update_turret(self, e, dt):
        e.data["shoot_cooldown"] -= dt
        # aim at player
        if e.data["shoot_cooldown"] <= 0:
            if dist(e.x, e.y, self.player.x, self.player.y) < 12:
                e.data["shoot_cooldown"] = 1.2
                dx = self.player.x - e.x
                dy = self.player.y - e.y
                mag = math.hypot(dx, dy)
                if mag > 0:
                    dx /= mag; dy /= mag
                    b = make_bullet(e.x, e.y, dx * 12, dy * 12, owner="enemy", damage=1)
                    self.bullets.append(b)
        e.state = "target" if dist(e.x, e.y, self.player.x, self.player.y) < 12 else "idle"
        e.data["flash"] = max(0, e.data.get("flash", 0) - dt)

    def _update_boss(self, e, dt, kind):
        e.data["flash"] = max(0, e.data.get("flash", 0) - dt)
        # simple: chase player, shoot periodically
        e.data["shoot_cooldown"] = e.data.get("shoot_cooldown", 0) - dt
        # move toward player (slow)
        dx = self.player.x - e.x
        dy = self.player.y - e.y
        mag = math.hypot(dx, dy)
        if mag > 0:
            dx /= mag; dy /= mag
            e.x += dx * e.speed * 0.5 * dt
            e.y += dy * e.speed * 0.5 * dt
        if e.data["shoot_cooldown"] <= 0:
            e.data["shoot_cooldown"] = 1.0
            # fire 8-way or laser
            for ang in (0, 0.78, 1.57, 2.36, 3.14, 3.93, 4.71, 5.5):
                import math as _m
                b = make_bullet(e.x, e.y, _m.cos(ang) * 8, _m.sin(ang) * 8, owner="enemy", damage=1)
                self.bullets.append(b)
        # contact damage
        if aabb_overlap(e.x, e.y, e.radius, self.player.x, self.player.y, self.player.radius):
            if self.player.data.get("invuln", 0) <= 0 and self.player.data.get("shield", 0) <= 0:
                self._damage_player(1)
                self.player.data["invuln"] = 0.5
        e.state = "idle"
        e.frame = int(self.game_time * 2) % 2

    def _explode(self, x, y, radius):
        for e in self.enemies:
            if e.alive and dist(e.x, e.y, x, y) <= radius:
                e.hp -= 2
                e.data["flash"] = 0.1
                if e.hp <= 0:
                    e.alive = False
                    e.state = "dying"
                    self.score += 10
                    self.explosions.append(make_explosion(e.x, e.y, "small", 3))
        self.explosions.append(make_explosion(x, y, "medium", 4))

    def _damage_player(self, amt):
        p = self.player
        if p.data.get("invuln", 0) > 0:
            return
        if p.data.get("shield", 0) > 0:
            return
        p.hp -= amt
        p.data["flash"] = 0.2
        p.data["invuln"] = 0.5
        if p.hp <= 0:
            p.hp = 0
            self.state = "gameover"
            self.highscore = max(self.highscore, self.score)
            self._save_highscore()

    def _interact(self):
        p = self.player
        # exit tile
        t = self.world.tile(p.x, p.y)
        if t == "X":
            # if collect_keys objective, require keys
            ld = get_level(self.level)
            if ld.get("objective") == "collect_keys":
                if p.data.get("keys", 0) >= ld.get("keys", 0):
                    self._complete_level()
            else:
                self._complete_level()
        # doors: just walkable

    def _complete_level(self):
        if self.level >= MAX_LEVEL:
            self.state = "win"
            self.highscore = max(self.highscore, self.score)
            self._save_highscore()
        else:
            self.state = "level_transition"
            self.level_complete_timer = 2.0
            self.transition_msg = f"LEVEL {self.level} COMPLETE"
            self.score += 100

    def _check_level_complete(self, ld):
        obj = ld.get("objective", "kill_all")
        if self.state != "playing":
            return
        # survive_timer
        if obj == "survive_timer":
            self.level_timer -= 1.0 / self.fps  # approximate; better use dt but called per frame? We'll handle dt separately
        # Actually level_timer should use dt; handled in update via a separate decrement below. Let's restructure: decrement level_timer by dt at top. We'll do here with dt? _check has no dt. We'll instead decrement in _update.
        # kill conditions:
        done = False
        if obj in ("kill_all", "clear_rooms", "mini_boss"):
            if not self.enemies and not self.enemies_to_spawn:
                done = True
        elif obj == "reach_exit":
            # handled by interact, but also auto if on X
            if self.world.tile(self.player.x, self.player.y) == "X":
                done = True
        elif obj == "boss":
            if not any(e.alive for e in self.enemies if e.data.get("kind") in ("butcher", "hydra", "maze_keeper", "machine", "nexus_core")):
                if not self.enemies:
                    done = True
        elif obj == "destroy_turrets":
            if not any(e.alive for e in self.enemies if e.data.get("kind") == "turret"):
                done = True
        elif obj == "collect_keys":
            if self.player.data.get("keys", 0) >= ld.get("keys", 5) and self.world.tile(self.player.x, self.player.y) == "X":
                done = True
        elif obj == "survive_waves":
            if getattr(self, "_waves_done", False) and not self.enemies and not self.enemies_to_spawn:
                done = True
        elif obj == "boss_rush":
            if not self.enemies and not self.enemies_to_spawn and self.level_timer <= 0:
                # simple: done when no enemies after all
                done = True
        elif obj == "survive_timer":
            if self.level_timer <= 0:
                done = True
        if done:
            self._complete_level()

    def _load_level(self, n):
        self.level = n
        self.state = "playing"
        self.enemies = []
        self.bullets = []
        self.pickups = []
        self.explosions = []
        self.keys_collected = 0
        self.wave_index = 0
        self.wave = 0
        self._wave_started = False
        self._waves_done = False
        self.enemies_to_spawn = []
        self.spawn_queue_timer = 0.0
        self.level_timer = 0.0
        ld = get_level(n)
        self._level_ld = ld
        # timer for survive levels
        if ld.get("objective") in ("survive_timer",):
            self.level_timer = float(ld.get("par", 60))
        if ld.get("timer_pressure"):
            self.level_timer = float(ld.get("par", 30))
        # map
        seed = self.seed + n * 12345
        grid, pstart, exit_pos, w, h = generate_level(n, seed=seed)
        # if map_file provided and n==1, load it
        if self.map_file and n == 1:
            try:
                lines = self._read_map_file(self.map_file)
                if lines:
                    grid = lines
                    # recompute size
                    h = len(grid)
                    w = max(len(r) for r in grid)
                    # pad
                    for r in grid:
                        while len(r) < w:
                            r.append(" ")
                    # player start / exit
                    from zombieshoot.world import World
                    tmp = World(grid)
                    exits = tmp.find_tiles("X")
                    exit_pos = exits[0] if exits else (w - 2, h - 2)
                    floors = tmp.find_tiles(".")
                    if floors:
                        pstart = (float(floors[0][0]) + 0.5, float(floors[0][1]) + 0.5)
            except Exception:
                pass
        from zombieshoot.world import World
        self.world = World(grid)
        self.player = make_player(pstart[0], pstart[1])
        if ld.get("one_hp"):
            self.player.max_hp = 1
            self.player.hp = 1
        # ammo scaling
        if n >= 2:
            self.player.data["max_ammo"] = 12
            self.player.data["ammo"] = 12
        if n >= 18:
            self.player.data["max_ammo"] = 15
            self.player.data["ammo"] = 15
        # hp scaling
        if n >= 6:
            self.player.max_hp += 2
            self.player.hp = self.player.max_hp
        if n >= 24:
            self.player.max_hp += 5
            self.player.hp = self.player.max_hp
        # weapon unlock
        if n >= 7:
            self.player.data["weapon"] = "fan"
        if n >= 13:
            self.player.data["weapon"] = "piercer"
        if n >= 19:
            self.player.data["weapon"] = "boomerang"
        if n >= 25:
            self.player.data["weapon"] = "explosive"
        # spawn enemies
        self._spawn_level_enemies(ld, seed)
        # pickups
        if ld.get("pickups"):
            for _ in range(4):
                self._spawn_pickup("health")
        # camera
        self.camera = Camera(self.view_w, self.view_h)
        self.camera.follow(self.player.x, self.player.y, self.world.w, self.world.h)
        # reset input
        # level_timer decrement handled in update; but need dt. We'll decrement in _update top.
        if self.level == 1 and self.state == "title":
            pass

    def _read_map_file(self, path):
        lines = []
        with open(path, encoding="utf-8") as f:
            for raw in f:
                if raw.strip().startswith("#"):
                    continue
                lines.append(list(raw.rstrip("\n")))
        # remove trailing empty
        while lines and not lines[-1]:
            lines.pop()
        return lines

    def _spawn_level_enemies(self, ld, seed):
        rng = random.Random(seed + 99)
        enemies_spec = ld.get("enemies", [])
        # waves levels: spawn first wave only
        if ld.get("waves") or ld.get("waves_big"):
            # don't spawn all now; wave system handles. But for survive_waves objective, start empty.
            if ld.get("waves"):
                self._start_wave(ld["waves"][0])
                self.wave = 1
                self._wave_started = True
            elif ld.get("waves_big"):
                self._start_wave(10)
                self.wave = 1
                self._wave_started = True
            return
        # boss levels
        for kind, count in enemies_spec:
            if kind in ("butcher", "hydra", "maze_keeper", "machine", "nexus_core", "enforcer"):
                # place boss at center open tile
                cx, cy = self.world.w // 2, self.world.h // 2
                # find nearest walkable
                for _ in range(50):
                    if is_walkable(self.world.tile(cx, cy)):
                        break
                    cx += self.rng.choice((-1, 0, 1))
                    cy += self.rng.choice((-1, 0, 1))
                e = make_enemy(kind, cx + 0.5, cy + 0.5, level=self.level)
                self.enemies.append(e)
            else:
                for _ in range(count):
                    self._spawn_one_enemy(kind)
        # gauntlet: spawn 5
        if ld.get("gauntlet"):
            for cnt in (5, 8, 10, 12, 15):
                for _ in range(cnt):
                    self._spawn_one_enemy("zombie")
        # continuous levels already spawned via enemies_spec above
        # turrets
        if ld.get("objective") == "destroy_turrets":
            for _ in range(2):
                # place turret on a walkable tile
                attempts = 0
                while attempts < 100:
                    attempts += 1
                    x = rng.randrange(1, self.world.w - 1)
                    y = rng.randrange(1, self.world.h - 1)
                    if is_walkable(self.world.tile(x, y)):
                        e = make_enemy("turret", x + 0.5, y + 0.5, level=self.level)
                        self.enemies.append(e)
                        break
        # spitter count already in enemies_spec

    def _spawn_pickup(self, kind):
        attempts = 0
        while attempts < 50:
            attempts += 1
            x = self.rng.randrange(1, self.world.w - 1)
            y = self.rng.randrange(1, self.world.h - 1)
            if is_walkable(self.world.tile(x, y)):
                self.pickups.append(make_pickup(kind, x + 0.5, y + 0.5))
                return

    def _update_level_timer(self, dt):
        if self.level_timer > 0:
            self.level_timer -= dt

    # Override _update to also decrement timer
    def _update_wrapped(self, dt):
        self._update_level_timer(dt)
        self._update(dt)

    # We'll monkeypatch in _loop? Instead call _update_level_timer inside _update. Add at top of _update playing.
    # (patched below via method override not needed; we'll just edit _update start)

    def _render(self):
        if self.H < 12 or self.W < 40:
            self.stdscr.clear()
            msg = "terminal too small (need 40x12)"
            try:
                self.stdscr.addstr(self.H // 2, max(0, (self.W - len(msg)) // 2), msg)
            except Exception:
                pass
            self.stdscr.refresh()
            return
        self.buf.clear()
        theme = apply_theme(self.theme_name, self.no_color)
        # map tiles
        cam_x = int(self.camera.x)
        cam_y = int(self.camera.y)
        for vy in range(self.view_h):
            wy = cam_y + vy
            for vx in range(self.view_w):
                wx = cam_x + vx
                if self.world is None:
                    ch = " "
                else:
                    if 0 <= wy < self.world.h and 0 <= wx < self.world.w:
                        ch = self.world.grid[wy][wx]
                    else:
                        ch = " "
                # color
                if self.no_color:
                    pair = 0
                else:
                    rgb = theme.get("floor", (20, 25, 35))
                    if ch == "#":
                        rgb = theme.get("wall", (70, 90, 120))
                    elif ch == "~":
                        rgb = (30, 80, 140)
                    elif ch == "+":
                        rgb = (180, 140, 80)
                    elif ch == "X":
                        rgb = (80, 255, 120)
                    elif ch == "^":
                        rgb = (200, 60, 60)
                    elif ch == "T":
                        rgb = (180, 80, 255)
                    elif ch in (">", "<", "v"):
                        rgb = (100, 100, 120)
                    elif ch == " ":
                        rgb = (2, 4, 8)
                    # lighting: if within 6 of player, use lit variant (brighter)
                    if self.player is not None and self.state in ("playing", "paused"):
                        if abs((wx + 0.5) - self.player.x) + abs((wy + 0.5) - self.player.y) <= 6:
                            rgb = tuple(min(255, c + 20) for c in rgb)
                    from zombieshoot.palette import TILE_COLORS
                    if ch in TILE_COLORS and not self.no_color:
                        # use palette tile color unless theme overrides wall/floor
                        if ch == "#":
                            rgb = theme.get("wall", TILE_COLORS[ch])
                        elif ch == ".":
                            rgb = theme.get("floor", TILE_COLORS[ch])
                        else:
                            rgb = TILE_COLORS.get(ch, rgb)
                    pair = self.color_mgr.pair_for_rgb(rgb)
                self.buf.put(vx, vy, ch, pair)

        # entities sorted by y
        if self.world is not None and self.state in ("playing", "paused", "level_transition"):
            ents = []
            for e in self.enemies:
                if e.alive or getattr(e, "_dying_t", 0) > 0:
                    ents.append(e)
            for b in self.bullets:
                ents.append(b)
            for pk in self.pickups:
                ents.append(pk)
            for ex in self.explosions:
                ents.append(ex)
            ents.sort(key=lambda e: e.y)
            for e in ents:
                sx = int(e.x - cam_x)
                sy = int(e.y - cam_y)
                if sy < 0 or sy >= self.view_h or sx < 0 or sx >= self.view_w:
                    continue
                # sprite
                sprite = self.sprites.get(e.sprite_id)
                frames = sprite["frames"]
                fi = e.frame % len(frames) if frames else 0
                fr = frames[fi] if frames else ["?"]
                # anchor
                from zombieshoot.sprites import anchor_offset, sprite_size
                aw, ah = anchor_offset(sprite)
                # color
                if self.no_color:
                    pair = 0
                else:
                    rgb = self._entity_color(e, theme)
                    pair = self.color_mgr.pair_for_rgb(rgb)
                for iy, line in enumerate(fr):
                    for ix, ch in enumerate(line):
                        if ch == " ":
                            continue
                        px = sx - aw + ix
                        py = sy - ah + iy
                        if 0 <= px < self.view_w and 0 <= py < self.view_h:
                            self.buf.put(px, py, ch, pair)
            # player
            if self.player is not None and self.state in ("playing", "paused"):
                p = self.player
                sx = int(p.x - cam_x)
                sy = int(p.y - cam_y)
                sprite = self.sprites.get("player")
                frames = sprite["frames"]
                fi = p.frame % len(frames)
                fr = frames[fi]
                from zombieshoot.sprites import anchor_offset
                aw, ah = anchor_offset(sprite)
                if self.no_color:
                    pair = 0
                else:
                    if p.data.get("flash", 0) > 0:
                        rgb = (255, 255, 255)
                    elif p.data.get("invuln", 0) > 0:
                        rgb = (200, 255, 200)
                    elif p.data.get("shield", 0) > 0:
                        rgb = (80, 200, 255)
                    else:
                        rgb = theme.get("player", (200, 220, 240))
                    pair = self.color_mgr.pair_for_rgb(rgb)
                for iy, line in enumerate(fr):
                    for ix, ch in enumerate(line):
                        if ch == " ":
                            continue
                        px = sx - aw + ix
                        py = sy - ah + iy
                        if 0 <= px < self.view_w and 0 <= py < self.view_h:
                            self.buf.put(px, py, ch, pair)
                # pickups chars override: pickups use their char
                # (already rendered as sprite gem; override char)
                for pk in self.pickups:
                    sx = int(pk.x - cam_x)
                    sy = int(pk.y - cam_y)
                    if 0 <= sx < self.view_w and 0 <= sy < self.view_h:
                        ch = pk.data.get("char", "◆")
                        if self.no_color:
                            pair = 0
                        else:
                            rgb = __import__("zombieshoot.palette", fromlist=["PICKUP_COLORS"]).PICKUP_COLORS.get(pk.data.get("kind"), (255, 100, 255))
                            # pulse
                            rgb = pulse(rgb, self.game_time, speed=5.0, amount=0.1)
                            pair = self.color_mgr.pair_for_rgb(rgb)
                        self.buf.put(sx, sy, ch, pair)

        # debug overlay
        if self.debug and self.state in ("playing", "paused"):
            # hitboxes
            if self.player is not None:
                px = int(self.player.x - cam_x)
                py = int(self.player.y - cam_y)
                if 0 <= px < self.view_w and 0 <= py < self.view_h:
                    self.buf.put(px, py, "X", self.color_mgr.pair_for_rgb((255, 0, 0)) if not self.no_color else 0)
            for e in self.enemies:
                if not e.alive:
                    continue
                ex = int(e.x - cam_x)
                ey = int(e.y - cam_y)
                if 0 <= ex < self.view_w and 0 <= ey < self.view_h:
                    pass

        # HUD
        self._render_hud(theme)

        # title / splash overlays
        if self.state == "title":
            self._render_title()
        elif self.state == "paused":
            self._render_paused()
        elif self.state == "level_transition":
            self._render_transition()
        elif self.state == "gameover":
            self._render_gameover()
        elif self.state == "win":
            self._render_win()

        # debug text (top-left) drawn into buf? We'll draw on stdscr after blit? Draw before refresh via buf text in top rows overlaying map top-left.
        if self.debug:
            fps_txt = f"FPS {self.fps_smooth:5.1f}  ENT {len(self.enemies)+len(self.bullets)+len(self.pickups)}  LVL {self.level}"
            self.buf.text(1, 0, fps_txt, self.color_mgr.pair_for_rgb((255, 255, 0)) if not self.no_color else 0)

        blit(self.stdscr, self.buf, self.color_mgr)

    def _entity_color(self, e, theme):
        from zombieshoot.palette import ENTITY_COLORS, pulse
        kind = e.data.get("kind", e.sprite_id)
        # map sprite_id to color key
        key = kind if kind in ENTITY_COLORS else e.sprite_id
        if key not in ENTITY_COLORS:
            # boss?
            if "butcher" in e.sprite_id:
                key = "butcher"
            elif "hydra" in e.sprite_id:
                key = "hydra"
            elif "maze" in e.sprite_id:
                key = "maze_keeper"
            elif "machine" in e.sprite_id:
                key = "machine"
            elif "nexus" in e.sprite_id:
                key = "nexus_core"
            elif "enforcer" in e.sprite_id:
                key = "enforcer"
            elif "turret" in e.sprite_id:
                key = "turret"
            else:
                key = "zombie"
        states = ENTITY_COLORS.get(key, ENTITY_COLORS["zombie"])
        # determine state
        st = "idle"
        if e.data.get("flash", 0) > 0:
            st = "damaged"
        elif not e.alive:
            st = "dying"
        elif key == "player":
            st = e.state if e.state in states else "idle"
        elif key in ("zombie", "crawler", "runner", "swarmling"):
            st = "walking" if e.state == "moving" else "idle"
            if e.state == "damaged":
                st = "damaged"
        elif key == "spitter":
            st = "idle"
        elif key == "turret":
            st = e.state if e.state in states else "idle"
        elif key in ("butcher", "hydra", "maze_keeper", "machine", "nexus_core", "enforcer"):
            st = "idle"
        if st not in states:
            st = list(states.keys())[0]
        rgb = states[st]
        # boss pulse
        if key in ("butcher", "hydra", "maze_keeper", "machine", "nexus_core"):
            rgb = pulse(rgb, self.game_time, speed=4.0, amount=0.15)
        # bullet color
        if e.team == "bullet":
            owner = e.data.get("owner", "player")
            if owner == "player":
                rgb = theme.get("bullet", (255, 255, 200))
            else:
                rgb = (255, 80, 80)
        # explosion color by frame
        if e.sprite_id == "explosion":
            idx = min(e.data.get("frame_idx", 0), 3)
            cols = [(255, 255, 255), (255, 220, 100), (255, 120, 40), (80, 40, 20)]
            rgb = cols[idx]
        # pickup color handled separately (not here since pickups rendered with override char)
        if e.team == "neutral" and e.sprite_id != "explosion" and "char" in (e.data or {}):
            # pickup
            from zombieshoot.palette import PICKUP_COLORS
            rgb = PICKUP_COLORS.get(e.data.get("kind"), (255, 100, 255))
            rgb = pulse(rgb, self.game_time, speed=5.0, amount=0.1)
        return rgb

    def _render_hud(self, theme):
        hud_y = self.view_h  # bottom 3 rows start
        # border line
        border_pair = self.color_mgr.pair_for_rgb(theme.get("hud", (180, 220, 255))) if not self.no_color else 0
        # clear hud rows
        for r in range(3):
            for x in range(self.view_w):
                self.buf.put(x, hud_y + r, " ", 0)
        # row 0: HP bar, AMMO bar, WAVE, SCORE
        # HP
        p = self.player if self.player else None
        if p is not None:
            hp = p.hp
            maxhp = p.max_hp
            bar_len = 20
            filled = int(bar_len * hp / max(maxhp, 1))
            col = hp_color(hp, maxhp)
            hp_pair = self.color_mgr.pair_for_rgb(col) if not self.no_color else 0
            self.buf.text(1, hud_y, "HP ", border_pair)
            for i in range(bar_len):
                ch = "█" if i < filled else "░"
                self.buf.put(4 + i, hud_y, ch, hp_pair if i < filled else self.color_mgr.pair_for_rgb((40, 40, 40)))
            self.buf.text(4 + bar_len + 1, hud_y, f"{hp}/{maxhp}", border_pair)
            # ammo
            ammo = p.data.get("ammo", 0)
            maxammo = p.data.get("max_ammo", 10)
            abar = 10
            afilled = int(abar * ammo / max(maxammo, 1))
            ammo_pair = self.color_mgr.pair_for_rgb((255, 220, 120)) if not self.no_color else 0
            ax = 4 + bar_len + 1 + 6
            self.buf.text(ax, hud_y, "AMMO ", border_pair)
            for i in range(abar):
                ch = "▮" if i < (ammo * abar // max(maxammo, 1)) else "▯"
                self.buf.put(ax + 5 + i, hud_y, ch, ammo_pair if i < (ammo * abar // max(maxammo, 1)) else self.color_mgr.pair_for_rgb((80, 80, 80)))
            ammo_txt = f" {ammo}/{maxammo}"
            self.buf.text(ax + 5 + abar, hud_y, ammo_txt, border_pair)
            # wave + score right-aligned
            wave_txt = f"WAVE {self.wave if self.wave>0 else self.level}  SCORE {self.score}"
            x = self.view_w - len(wave_txt) - 1
            if x < 0:
                x = 0
            self.buf.text(x, hud_y, wave_txt, border_pair)
        else:
            self.buf.text(1, hud_y, "HP --  AMMO --", border_pair)

        # row 1: level name + timer + keys
        ld = get_level(self.level) if self.world is not None else {}
        name = ld.get("act", "")
        info = f"LVL {self.level}  {name}"
        if ld.get("objective") in ("survive_timer",) or ld.get("timer_pressure"):
            t = max(0, int(self.level_timer))
            col = (255, 80, 80) if t < 10 else (200, 200, 220)
            self.buf.text(1, hud_y + 1, info, border_pair)
            txt = f"TIME {t}"
            self.buf.text(self.view_w - len(txt) - 1, hud_y + 1, txt, self.color_mgr.pair_for_rgb(col) if not self.no_color else 0)
        else:
            self.buf.text(1, hud_y + 1, info, border_pair)
        if self.player is not None and self.player.data.get("keys", 0) > 0:
            kt = f"KEYS {self.player.data['keys']}"
            self.buf.text(self.view_w // 2, hud_y + 1, kt, border_pair)

        # row 2: controls hint
        hint = "WASD move  SPACE shoot  R reload  E interact  P pause  Q quit"
        self.buf.text(1, hud_y + 2, hint[:self.view_w - 2], self.color_mgr.pair_for_rgb((100, 100, 120)) if not self.no_color else 0)

        # debug extra
        if self.debug:
            dbg = f"seed={self.seed} fps={self.fps_smooth:.1f}"
            self.buf.text(1, hud_y + 2, dbg, self.color_mgr.pair_for_rgb((255, 255, 0)) if not self.no_color else 0)

    def _render_title(self):
        title = [
            "  ______   ___   __  __  ____  ___  _____ _   _ _____ ____",
            " |___  /  / _ \\ |  \\/  || __ )|_ _|| ____| | | | ____|  _ \\",
            "    / /  | | | || |\\/| ||  _ \\ | | |  _| | |_| |  _| | | | |",
            "   / /__ | |_| || |  | || |_) || | | |___|  _  | |___| |_| |",
            "  /_____| \\___/ |_|  |_||____/|___||_____|_| |_|_____|____/",
            "                  ZOMBIESHOOT - TERMINAL SURVIVAL",
            "                        [Press ENTER to start]",
        ]
        start_y = max(0, (self.view_h - len(title)) // 2)
        pair = self.color_mgr.pair_for_rgb((180, 220, 255)) if not self.no_color else 0
        for i, line in enumerate(title):
            x = max(0, (self.view_w - len(line)) // 2)
            self.buf.text(x, start_y + i, line, pair)
        # highscore
        hs = f"High score: {self.highscore}"
        self.buf.text((self.view_w - len(hs)) // 2, start_y + len(title) + 1, hs, pair)
        # if ENTER pressed, start
        if self.input.just(10) or self.input.just(13) or self.input.just(ord("\n")):
            self._load_level(1)
            self.state = "playing"

    def _render_paused(self):
        msg = "PAUSED  (P to resume)"
        x = (self.view_w - len(msg)) // 2
        y = self.view_h // 2
        pair = self.color_mgr.pair_for_rgb((200, 200, 220)) if not self.no_color else 0
        self.buf.text(x, y, msg, pair)

    def _render_transition(self):
        msg = self.transition_msg
        x = (self.view_w - len(msg)) // 2
        y = self.view_h // 2
        pair = self.color_mgr.pair_for_rgb((100, 255, 150)) if not self.no_color else 0
        self.buf.text(x, y, msg, pair)
        sub = "Next level loading..."
        self.buf.text((self.view_w - len(sub)) // 2, y + 1, sub, pair)

    def _render_gameover(self):
        lines = [
            "  GAME OVER",
            f"  SCORE {self.score}   LEVEL {self.level}",
            "  [R] retry   [Q] quit",
        ]
        y = self.view_h // 2 - 1
        pair = self.color_mgr.pair_for_rgb((255, 80, 80)) if not self.no_color else 0
        for i, line in enumerate(lines):
            x = (self.view_w - len(line)) // 2
            self.buf.text(x, y + i, line, pair)

    def _render_win(self):
        lines = [
            "  YOU WIN!",
            f"  SCORE {self.score}",
            "  [R] title   [Q] quit",
        ]
        y = self.view_h // 2 - 1
        pair = self.color_mgr.pair_for_rgb((100, 255, 150)) if not self.no_color else 0
        for i, line in enumerate(lines):
            x = (self.view_w - len(line)) // 2
            self.buf.text(x, y + i, line, pair)
        # save highscore already
