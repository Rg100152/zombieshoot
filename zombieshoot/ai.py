"""Simple BFS pathfinding for zombies."""
from collections import deque


def bfs_path(world, start, goal, max_nodes=400):
    """Return list of (x,y) steps from start to goal (tile coords), or []."""
    sx, sy = int(start[0]), int(start[1])
    gx, gy = int(goal[0]), int(goal[1])
    if (sx, sy) == (gx, gy):
        return []
    if not world.in_bounds(sx, sy) or not world.in_bounds(gx, gy):
        return []
    # 8-neighbor
    q = deque()
    q.append((sx, sy))
    came = {(sx, sy): None}
    nodes = 0
    while q and nodes < max_nodes:
        cx, cy = q.popleft()
        nodes += 1
        if (cx, cy) == (gx, gy):
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            nx, ny = cx + dx, cy + dy
            if (nx, ny) in came:
                continue
            if not world.in_bounds(nx, ny):
                continue
            if not world.grid[ny][nx] if False else True:
                pass
            from zombieshoot.world import is_walkable
            if not is_walkable(world.tile(nx, ny)):
                continue
            came[(nx, ny)] = (cx, cy)
            q.append((nx, ny))
    if (gx, gy) not in came:
        return []
    # reconstruct
    path = []
    cur = (gx, gy)
    while cur is not None and cur != (sx, sy):
        path.append(cur)
        cur = came[cur]
    path.reverse()
    return path
