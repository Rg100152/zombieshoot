"""Weapon definitions and fire logic."""
WEAPONS = {
    "shuriken":  {"damage": 1, "speed": 20.0, "cooldown": 0.25, "spread": 1, "pierce": 0, "aoe": 0.0, "ammo_cost": 1},
    "fan":       {"damage": 1, "speed": 18.0, "cooldown": 0.4,  "spread": 3, "pierce": 0, "aoe": 0.0, "ammo_cost": 1},
    "piercer":   {"damage": 1, "speed": 22.0, "cooldown": 0.3,  "spread": 1, "pierce": 2, "aoe": 0.0, "ammo_cost": 1},
    "boomerang": {"damage": 2, "speed": 14.0, "cooldown": 0.6,  "spread": 1, "pierce": 0, "aoe": 0.0, "ammo_cost": 1, "returning": True},
    "explosive": {"damage": 1, "speed": 16.0, "cooldown": 0.7,  "spread": 1, "pierce": 0, "aoe": 2.0, "ammo_cost": 2},
}


def fire_weapon(player, weapon_name, bullets_list):
    import math
    w = WEAPONS.get(weapon_name, WEAPONS["shuriken"])
    d = player.data
    if d["reloading"]:
        return False
    if d["ammo"] < w["ammo_cost"]:
        # auto reload
        d["reloading"] = True
        d["reload_timer"] = 1.5
        return False
    # facing vector
    fx, fy = 0.0, 0.0
    f = player.facing
    if f == "up":
        fy = -1
    elif f == "down":
        fy = 1
    elif f == "left":
        fx = -1
    elif f == "right":
        fx = 1
    if fx == 0 and fy == 0:
        fy = 1
    # spread angles
    angles = [0.0]
    if w["spread"] == 3:
        angles = [-0.3, 0.0, 0.3]
    elif w["spread"] == 5:
        angles = [-0.6, -0.3, 0.0, 0.3, 0.6]
    for a in angles:
        cos = math.cos(a)
        sin = math.sin(a)
        vx = (fx * cos - fy * sin) * w["speed"]
        vy = (fx * sin + fy * cos) * w["speed"]
        b = __import__("zombieshoot.entities", fromlist=["make_bullet"]).make_bullet(
            player.x, player.y, vx, vy, owner="player", damage=w["damage"],
            pierce=w["pierce"], aoe=w["aoe"])
        bullets_list.append(b)
    d["ammo"] -= w["ammo_cost"]
    player.cooldown = w["cooldown"]
    player.state = "shooting"
    player.timer = 0.1
    return True
