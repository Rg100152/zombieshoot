"""Color themes and helpers for zombieshoot."""
import math


def rgb_to_256(r, g, b):
    """Map an RGB triple to the nearest xterm-256 index."""
    # grayscale ramp
    if r == g == b:
        if r < 8:
            return 16
        if r > 248:
            return 231
        return 232 + (r - 8) // 10
    # 6x6x6 color cube
    ri = round(r / 255.0 * 5)
    gi = round(g / 255.0 * 5)
    bi = round(b / 255.0 * 5)
    return 16 + 36 * ri + 6 * gi + bi


# Base theme overrides: only terrain/player/enemy/bullet/hud keys.
THEMES = {
    "steel": {"wall": (70, 90, 120), "floor": (20, 25, 35), "player": (200, 220, 240),
              "enemy": (120, 160, 60), "bullet": (255, 255, 200), "hud": (180, 220, 255)},
    "toxic": {"wall": (40, 90, 40), "floor": (10, 25, 10), "player": (200, 255, 200),
              "enemy": (200, 80, 180), "bullet": (180, 255, 100), "hud": (150, 255, 150)},
    "ember": {"wall": (120, 40, 20), "floor": (30, 10, 5), "player": (255, 240, 200),
              "enemy": (255, 80, 40), "bullet": (255, 200, 80), "hud": (255, 180, 120)},
    "mono":  {"wall": (120, 120, 120), "floor": (20, 20, 20), "player": (255, 255, 255),
              "enemy": (200, 200, 200), "bullet": (180, 180, 180), "hud": (220, 220, 220)},
}

# Per-entity-type base colors (RGB) for the "steel" theme; themes override only the
# generic enemy color, applied to zombie. Other enemies keep their identity colors.
ENTITY_COLORS = {
    "player":    {"idle": (200, 220, 240), "moving": (180, 210, 245), "shooting": (255, 255, 255),
                   "damaged": (255, 120, 120), "invuln": (200, 255, 200), "dead": (80, 80, 80)},
    "zombie":    {"idle": (120, 160, 60), "walking": (140, 180, 70), "attack": (180, 220, 80),
                   "damaged": (255, 100, 100), "dying": (80, 60, 30)},
    "crawler":   {"idle": (180, 120, 60), "moving": (220, 150, 70), "attack": (255, 180, 80),
                   "damaged": (255, 100, 100), "dying": (80, 60, 30)},
    "runner":    {"idle": (220, 80, 120), "moving": (255, 100, 140), "attack": (255, 60, 100),
                   "damaged": (255, 100, 100), "dying": (80, 60, 30)},
    "spitter":   {"idle": (140, 80, 200), "charge": (180, 100, 255), "fire": (255, 180, 255),
                   "damaged": (255, 100, 100), "dying": (80, 60, 30)},
    "swarmling": {"idle": (255, 200, 60), "moving": (255, 220, 80), "damaged": (255, 100, 100),
                   "dying": (80, 60, 30)},
    "turret":    {"idle": (90, 90, 100), "target": (160, 160, 180), "fire": (255, 80, 80),
                   "dead": (40, 40, 40)},
    "enforcer":  {"idle": (80, 120, 160), "shield": (120, 180, 255), "break": (255, 150, 60),
                   "attack": (255, 90, 60), "damaged": (255, 100, 100), "dying": (80, 60, 30)},
    "butcher":   {"idle": (180, 40, 40), "charge": (255, 60, 40), "stun": (255, 200, 100),
                   "enraged": (255, 20, 20), "damaged": (255, 100, 100), "dying": (80, 60, 30)},
    "hydra":     {"idle": (60, 180, 120), "split": (80, 220, 160), "attack": (255, 100, 180),
                   "regen": (120, 255, 180), "damaged": (255, 100, 100), "dying": (80, 60, 30)},
    "maze_keeper": {"idle": (100, 80, 180), "teleport": (200, 160, 255), "trap": (255, 140, 60),
                   "attack": (255, 80, 200), "damaged": (255, 100, 100), "dying": (80, 60, 30)},
    "machine":   {"idle": (100, 100, 110), "laser_charge": (255, 60, 60), "laser_fire": (255, 255, 200),
                   "summon": (100, 200, 255), "charge": (255, 150, 60), "damaged": (255, 120, 120),
                   "dying": (80, 60, 30)},
    "nexus_core": {"p1_neutral": (180, 180, 220), "p1_laser": (255, 80, 200), "p2_teleport": (100, 180, 255),
                   "p2_summon": (180, 100, 255), "p3_enraged": (255, 40, 40), "p3_all": (255, 100, 255),
                   "damaged": (255, 100, 100), "dying": (255, 255, 255)},
}

PICKUP_COLORS = {
    "health": (255, 60, 100), "ammo": (255, 200, 60), "key": (255, 220, 80),
    "shield": (80, 200, 255), "speed": (120, 255, 120), "gem": (255, 100, 255),
}

TILE_COLORS = {
    "#": (70, 90, 120), ".": (20, 25, 35), "~": (30, 80, 140), "+": (180, 140, 80),
    "X": (80, 255, 120), "^": (200, 60, 60), "T": (180, 80, 255), ">": (100, 100, 120),
    " ": (2, 4, 8), "♣": (40, 90, 40), "=": (100, 100, 120), "[": (100, 100, 120),
    "]": (100, 100, 120), "`": (60, 60, 70), "O": (80, 120, 160), "0": (40, 80, 120),
    "1": (40, 80, 120), "!": (200, 60, 60), "░": (60, 40, 80), "╬": (90, 90, 100),
    "▲": (200, 60, 60), "▓": (80, 80, 90), "*": (180, 80, 40), "♣": (40, 90, 40),
}

HUD_COLORS = {
    "hp_high": (100, 255, 120), "hp_mid": (255, 220, 80), "hp_low": (255, 60, 60),
    "hp_bg": (40, 40, 40), "ammo_full": (255, 220, 120), "ammo_empty": (80, 80, 80),
    "score": (180, 220, 255), "wave": (255, 180, 120), "timer": (200, 200, 220),
    "timer_urgent": (255, 80, 80), "combo": (255, 200, 60), "border": (70, 90, 120),
}

BULLET_COLORS = {
    "player": (255, 255, 200), "spitter": (200, 80, 255), "turret": (255, 80, 80),
    "boss_laser": (255, 255, 200),
}

EXPLOSION_COLORS = {
    "small": [(255, 255, 255), (255, 220, 100), (255, 120, 40), (80, 40, 20)],
}


def pulse(color, t, speed=4.0, amount=0.15):
    p = 1.0 - amount + amount * (0.5 + 0.5 * math.sin(t * speed))
    return tuple(int(c * p) for c in color)


def flash(color, t, flash_time=0.1):
    if t < flash_time:
        return (255, 255, 255)
    fade = min(1.0, (t - flash_time) / 0.2)
    return tuple(int(255 * (1 - fade) + c * fade) for c in color)


def hp_color(hp, max_hp):
    if max_hp <= 0:
        return (255, 60, 60)
    pct = hp / max_hp
    if pct > 0.5:
        return (100, 255, 120)
    if pct > 0.25:
        return (255, 220, 80)
    return (255, 60, 60)


def apply_theme(theme_name, no_color=False):
    """Return a dict of resolved colors for the theme."""
    if no_color:
        t = THEMES["mono"]
    else:
        t = THEMES.get(theme_name, THEMES["steel"])
    return t
