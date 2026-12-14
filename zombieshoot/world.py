"""Grid world, tile lookup, collision."""
WALKABLE = set(".+X~^T>♣=*`O01!░╬▲▓ ")
# Actually refine: walkable tiles
WALKABLE = set(".+X~T>")
SLOW_TILES = set("~")
DAMAGE_TILES = set("^*")  # spikes/lava (instant-ish)
BLOCKS_LOS = set("# ╣╗╝╚╔═╬▓")


def is_walkable(ch):
    if ch in ("#", " ", "╬", "▓", "╗", "╝", "╚", "╔", "═", "║"):
        return False
    # default: known walkable
    if ch in WALKABLE:
        return True
    # letters/known passable
    if ch in (".", "+", "X", "~", "T", ">", "♣", "=", "[", "]", "`", "O", "0", "1", "!", "░", "▲", "*"):
        return True
    return False


def blocks_los(ch):
    return ch in ("#", " ", "╬", "▓", "╗", "╝", "╚", "╔", "═", "║", "[", "]") or ch == ""


class World:
    def __init__(self, grid_lines):
        self.grid = [list(row) for row in grid_lines]
        self.h = len(self.grid)
        self.w = max((len(r) for r in self.grid), default=0)
        # pad rows
        for r in self.grid:
            while len(r) < self.w:
                r.append(" ")

    def tile(self, x, y):
        xi, yi = int(x), int(y)
        if yi < 0 or yi >= self.h or xi < 0 or xi >= self.w:
            return " "
        return self.grid[yi][xi]

    def set_tile(self, x, y, ch):
        xi, yi = int(x), int(y)
        if 0 <= yi < self.h and 0 <= xi < self.w:
            self.grid[yi][xi] = ch

    def in_bounds(self, x, y):
        return 0 <= int(y) < self.h and 0 <= int(x) < self.w

    def find_tiles(self, ch):
        res = []
        for yi, row in enumerate(self.grid):
            for xi, c in enumerate(row):
                if c == ch:
                    res.append((xi, yi))
        return res

    def neighbors_walkable(self, x, y):
        out = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            nx, ny = x + dx, y + dy
            if self.in_bounds(nx, ny) and is_walkable(self.tile(nx, ny)):
                out.append((nx, ny))
        return out


def resolve_move(world, x, y, dx, dy, radius=0.35, entities=None):
    """Axis-separated movement with slide. Returns (nx, ny)."""
    entities = entities or []
    # X axis
    nx = x + dx
    if _collides(world, nx, y, radius, entities):
        nx = x
    # Y axis
    ny = y + dy
    if _collides(world, nx, ny, radius, entities):
        ny = y
    return nx, ny


def _collides(world, x, y, radius, entities):
    # tile collision: check the four corners of the AABB
    r = radius
    for cx, cy in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
        t = world.tile(cx, cy)
        if not is_walkable(t):
            return True
    # entity collision (solid entities) - skip for now, handled separately
    return False
