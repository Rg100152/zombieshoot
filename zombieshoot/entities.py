"""Entity data model."""
from dataclasses import dataclass, field
import math


@dataclass
class Entity:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    hp: int = 10
    max_hp: int = 10
    sprite_id: str = "player"
    frame: int = 0
    facing: str = "down"
    cooldown: float = 0.0
    team: str = "neutral"
    radius: float = 0.35
    speed: float = 0.0
    state: str = "idle"
    timer: float = 0.0  # generic timer (flash, explosion frames)
    alive: bool = True
    # extra data
    data: dict = field(default_factory=dict)


def aabb_overlap(ax, ay, ar, bx, by, br):
    return abs(ax - bx) < (ar + br) and abs(ay - by) < (ar + br)


def dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


# Player
def make_player(x, y):
    e = Entity(x=x, y=y, hp=20, max_hp=20, sprite_id="player", team="player",
               radius=0.35, speed=4.0, state="idle")
    e.data = {"ammo": 10, "max_ammo": 10, "reload_timer": 0.0, "reloading": False,
              "invuln": 0.0, "score": 0, "keys": 0, "shield": 0.0, "speed_boost": 0.0,
              "flash": 0.0, "weapon": "shuriken"}
    return e


ENEMY_STATS = {
    "zombie":    {"hp": 3, "speed": 2.5, "sprite": "zombie", "radius": 0.35},
    "crawler":   {"hp": 1, "speed": 4.0, "sprite": "crawler", "radius": 0.3},
    "runner":    {"hp": 2, "speed": 6.0, "sprite": "runner", "radius": 0.3},
    "spitter":   {"hp": 4, "speed": 2.0, "sprite": "spitter", "radius": 0.35},
    "swarmling": {"hp": 1, "speed": 5.0, "sprite": "swarmling", "radius": 0.25},
    "turret":    {"hp": 6, "speed": 0.0, "sprite": "turret", "radius": 0.4},
    "enforcer":  {"hp": 80, "speed": 2.0, "sprite": "enforcer", "radius": 0.4},
    "butcher":   {"hp": 100, "speed": 1.5, "sprite": "butcher", "radius": 0.5},
    "hydra":     {"hp": 120, "speed": 2.0, "sprite": "hydra", "radius": 0.5},
    "maze_keeper": {"hp": 150, "speed": 2.5, "sprite": "maze_keeper", "radius": 0.5},
    "machine":   {"hp": 200, "speed": 1.0, "sprite": "machine", "radius": 0.6},
    "nexus_core": {"hp": 300, "speed": 1.5, "sprite": "nexus_core", "radius": 0.7},
}


def make_enemy(kind, x, y, level=1):
    st = ENEMY_STATS.get(kind, ENEMY_STATS["zombie"])
    hp = st["hp"] + (level * 2 if kind not in ("butcher", "hydra", "maze_keeper", "machine", "nexus_core", "enforcer") else 0)
    # bosses/enforcer use fixed hp from stats (already scaled in stats)
    e = Entity(x=x, y=y, hp=hp, max_hp=hp, sprite_id=st["sprite"], team="enemy",
               radius=st["radius"], speed=st["speed"], state="idle")
    e.data = {"kind": kind, "path": [], "path_timer": 0.0, "shoot_cooldown": 0.0,
              "flash": 0.0, "shield": (kind == "enforcer"), "phase": 0}
    return e


def make_bullet(x, y, vx, vy, owner="player", damage=1, sprite="bullet", pierce=0, aoe=0.0):
    e = Entity(x=x, y=y, vx=vx, vy=vy, hp=1, max_hp=1, sprite_id=sprite, team="bullet",
               radius=0.15, speed=0.0, state="idle")
    e.data = {"owner": owner, "damage": damage, "pierce": pierce, "aoe": aoe,
              "life": 2.0, "flash": 0.0}
    return e


def make_pickup(kind, x, y):
    e = Entity(x=x, y=y, hp=1, max_hp=1, sprite_id="gem", team="neutral",
               radius=0.3, speed=0.0, state="idle")
    e.data = {"kind": kind, "flash": 0.0}
    # use char mapping via sprite_id not enough; store char
    e.data["char"] = {"health": "♥", "ammo": "▮", "key": "⚿", "shield": "◈",
                      "speed": "»", "gem": "◆"}.get(kind, "◆")
    return e


def make_explosion(x, y, size="small", frames=3):
    e = Entity(x=x, y=y, hp=1, max_hp=1, sprite_id="explosion", team="neutral",
               radius=0.0, speed=0.0, state="idle")
    e.data = {"size": size, "frames": frames, "frame_timer": 0.0, "frame_idx": 0,
              "life": frames * 0.1}
    return e
