"""Procedural map generation."""
import random

from zombieshoot.world import is_walkable


BIOME_TILES = {
    1: ("#", "."),   # bunker
    2: ("#", "."),   # (sewers use ~)
    3: ("#", "."),
    4: ("#", "."),
    5: ("#", "."),
}


def _empty(w, h, wall="#", floor="."):
    grid = [[wall] * w for _ in range(h)]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            grid[y][x] = floor
    return grid


def _add_rooms(grid, rng, n=5):
    h = len(grid); w = len(grid[0])
    for _ in range(n):
        rw = rng.randint(3, 7)
        rh = rng.randint(3, 6)
        rx = rng.randint(1, w - rw - 1)
        ry = rng.randint(1, h - rh - 1)
        for y in range(ry, ry + rh):
            for x in range(rx, rx + rw):
                grid[y][x] = "."


def generate_level(level, seed=None):
    rng = random.Random(seed if seed is not None else random.randrange(10**9))
    rng2 = random.Random((seed or 0) + level * 7919)
    # dimensions scale
    base_w = 22 + (level // 5) * 4
    base_h = 13 + (level // 5) * 3
    w = min(base_w, 60)
    h = min(base_h, 28)

    from zombieshoot.levels import get_level
    ld = get_level(level)
    act = ld.get("act", "THE AWAKENING")
    biome = (level - 1) // 6  # 0..4

    # wall/floor chars
    wall = "#"
    floor = "."
    if "water" in ld and ld.get("water"):
        pass

    grid = _empty(w, h, wall, floor)

    # maze levels: recursive backtracking maze
    if ld.get("maze"):
        _gen_maze(grid, rng)
    else:
        _add_rooms(grid, rng, n=4 + biome)
        _carve_corridors(grid, rng)
        # ensure openness
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                if rng.random() < 0.05:
                    grid[y][x] = "."

    # hazards
    if ld.get("spikes"):
        _scatter(grid, rng, "^", 8)
    if ld.get("lava"):
        _scatter(grid, rng, "~", 12)  # lava uses ~ red? we'll treat ~ as water-slow; lava as ^? spec says ~ red. Keep ~.
    if ld.get("water"):
        _scatter(grid, rng, "~", 15)
    if ld.get("conveyors"):
        for ch in (">", "<", "v", "^"):
            _scatter(grid, rng, ">", 4)

    # teleporters
    if ld.get("teleporters"):
        _scatter(grid, rng, "T", 4)

    # turrets placed as tiles? turrets are entities; mark spawn floor
    # exit tile
    exit_pos = _place_exit(grid, rng)
    # player start
    player_start = _place_player_start(grid, rng, exit_pos)

    # keys for collect_keys
    if ld.get("keys"):
        _scatter(grid, rng, "K", ld["keys"]) if False else None
        # use 'k' lowercase? spec uses key pickup entity; we'll spawn pickups via level. Mark spawn points separately.

    return grid, player_start, exit_pos, w, h


def _gen_maze(grid, rng):
    h = len(grid); w = len(grid[0])
    # fill with walls
    for y in range(h):
        for x in range(w):
            grid[y][x] = "#"
    # recursive backtracking on odd cells
    stack = [(1, 1)]
    grid[1][1] = "."
    visited = {(1, 1)}
    while stack:
        x, y = stack[-1]
        nbrs = []
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            nx, ny = x + dx, y + dy
            if 1 <= nx < w - 1 and 1 <= ny < h - 1 and (nx, ny) not in visited:
                nbrs.append((nx, ny, dx, dy))
        if nbrs:
            nx, ny, dx, dy = rng.choice(nbrs)
            grid[y + dy // 2][x + dx // 2] = "."
            grid[ny][nx] = "."
            visited.add((nx, ny))
            stack.append((nx, ny))
        else:
            stack.pop()


def _carve_corridors(grid, rng):
    h = len(grid); w = len(grid[0])
    # horizontal corridors
    for _ in range(3):
        y = rng.randint(2, h - 3)
        for x in range(1, w - 1):
            grid[y][x] = "."


def _scatter(grid, rng, ch, n):
    h = len(grid); w = len(grid[0])
    placed = 0
    tries = 0
    while placed < n and tries < n * 20:
        tries += 1
        x = rng.randint(1, w - 2)
        y = rng.randint(1, h - 2)
        if grid[y][x] == ".":
            grid[y][x] = ch
            placed += 1


def _place_exit(grid, rng):
    h = len(grid); w = len(grid[0])
    # try far corner
    candidates = [(x, y) for y in range(1, h - 1) for x in range(1, w - 1) if grid[y][x] == "."]
    if not candidates:
        return (w - 2, h - 2)
    # pick one far from center
    c = rng.choice(candidates[-5:] if len(candidates) > 5 else candidates)
    grid[c[1]][c[0]] = "X"
    return c


def _place_player_start(grid, rng, exit_pos):
    h = len(grid); w = len(grid[0])
    candidates = [(x, y) for y in range(1, h - 1) for x in range(1, w - 1) if grid[y][x] == "."]
    if not candidates:
        return (1.0, 1.0)
    # pick far from exit
    best = max(candidates, key=lambda c: abs(c[0] - exit_pos[0]) + abs(c[1] - exit_pos[1]))
    # ensure not too close? fine
    return (float(best[0]) + 0.5, float(best[1]) + 0.5)
