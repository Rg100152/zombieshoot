"""Camera with dead-zone."""
class Camera:
    def __init__(self, view_w, view_h):
        self.view_w = view_w
        self.view_h = view_h
        self.x = 0.0
        self.y = 0.0

    def resize(self, view_w, view_h):
        self.view_w = view_w
        self.view_h = view_h

    def follow(self, px, py, world_w, world_h):
        # dead-zone: keep player in central 40%
        dz_w = self.view_w * 0.4
        dz_h = self.view_h * 0.4
        left = self.x + (self.view_w - dz_w) / 2
        right = left + dz_w
        top = self.y + (self.view_h - dz_h) / 2
        bottom = top + dz_h
        if px < left:
            self.x += px - left
        elif px > right:
            self.x += px - right
        if py < top:
            self.y += py - top
        elif py > bottom:
            self.y += py - bottom
        # clamp to map bounds
        max_x = max(0, world_w - self.view_w)
        max_y = max(0, world_h - self.view_h)
        self.x = max(0, min(self.x, max_x))
        self.y = max(0, min(self.y, max_y))
