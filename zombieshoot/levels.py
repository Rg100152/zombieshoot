"""Level registry and definitions (30 levels, 5 acts)."""
ACTS = [
    ("THE AWAKENING", 1, 6),
    ("THE HORDE", 7, 12),
    ("THE LABYRINTH", 13, 18),
    ("THE FACTORY", 19, 24),
    ("THE NEXUS", 25, 30),
]


def act_for_level(n):
    for name, lo, hi in ACTS:
        if lo <= n <= hi:
            return name
    return "ENDLESS"


# Per-level definitions: objective, par time, enemy spawn table, special flags.
LEVEL_DEFS = {}


def _def(n, objective, par, enemies, **kw):
    LEVEL_DEFS[n] = {"level": n, "objective": objective, "par": par,
                     "enemies": enemies, "act": act_for_level(n), **kw}


# Act 1
_def(1, "kill_all", 30, [("zombie", 3)], tutorial=True)
_def(2, "kill_all", 45, [("zombie", 6)])
_def(3, "reach_exit", 40, [("zombie", 8), ("crawler", 1)])
_def(4, "kill_all", 60, [("zombie", 10)], pickups=True)
_def(5, "survive_timer", 60, [("zombie", 12)], continuous=True)
_def(6, "boss", 90, [("butcher", 1)])

# Act 2
_def(7, "survive_waves", 90, [("zombie", 5)], waves=[5, 5, 8])
_def(8, "kill_all", 50, [("runner", 10)])
_def(9, "kill_all", 70, [("spitter", 6)], water=True)
_def(10, "survive_timer", 45, [("swarmling", 30)], continuous=True)
_def(11, "collect_keys", 80, [("zombie", 8), ("runner", 7)], keys=5)
_def(12, "boss", 120, [("hydra", 1)])

# Act 3
_def(13, "reach_exit", 45, [], fog=True, maze=True)
_def(14, "kill_all", 60, [("zombie", 8)], spikes=True)
_def(15, "kill_all", 75, [("zombie", 12)], water=True)
_def(16, "kill_all", 90, [("zombie", 10), ("spitter", 1)], fog=True, flashlight=True)
_def(17, "kill_all", 80, [("zombie", 8), ("runner", 7)], teleporters=True)
_def(18, "boss", 120, [("maze_keeper", 1)])

# Act 4
_def(19, "kill_all", 60, [("zombie", 10)], conveyors=True)
_def(20, "destroy_turrets", 70, [("turret", 2)])
_def(21, "survive_timer", 60, [("runner", 12)], lava=True)
_def(22, "clear_rooms", 150, [], gauntlet=True)
_def(23, "mini_boss", 90, [("enforcer", 1), ("turret", 2)])
_def(24, "boss", 150, [("machine", 1)])

# Act 5
_def(25, "kill_all", 120, [("zombie", 6), ("crawler", 4), ("runner", 4), ("spitter", 3), ("swarmling", 3)])
_def(26, "kill_all", 30, [("zombie", 25)], timer_pressure=True)
_def(27, "kill_all", 60, [("zombie", 10), ("spitter", 2)], one_hp=True)
_def(28, "survive_waves", 180, [], waves_big=True)
_def(29, "boss_rush", 240, [("butcher", 1), ("hydra", 1), ("maze_keeper", 1), ("machine", 1)], half_hp=True)
_def(30, "boss", 300, [("nexus_core", 1)])


def get_level(n):
    if n in LEVEL_DEFS:
        return LEVEL_DEFS[n]
    # endless scaling
    import random
    enemies = [("zombie", 3 + n // 2)]
    return {"level": n, "objective": "kill_all", "par": 60 + n, "enemies": enemies,
            "act": "ENDLESS"}


MAX_LEVEL = 30
