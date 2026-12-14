"""Framebuffer rendering to curses."""
import curses

from zombieshoot.palette import rgb_to_256


class RenderBuffer:
    def __init__(self, h, w):
        self.h = h
        self.w = w
        # each cell: (char, color_pair_id)
        self.grid = [[(" ", 0) for _ in range(w)] for _ in range(h)]

    def resize(self, h, w):
        self.h = h
        self.w = w
        self.grid = [[(" ", 0) for _ in range(w)] for _ in range(h)]

    def clear(self):
        for y in range(self.h):
            row = self.grid[y]
            for x in range(self.w):
                row[x] = (" ", 0)

    def put(self, x, y, ch, pair):
        if 0 <= y < self.h and 0 <= x < self.w:
            self.grid[y][x] = (ch, pair)

    def text(self, x, y, s, pair):
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, pair)


class ColorManager:
    def __init__(self, stdscr, no_color=False):
        self.stdscr = stdscr
        self.no_color = no_color
        self._pair_cache = {}  # fg256 -> pair_id
        self._next_pair = 1
        # reserve pair 0 = default
        if not no_color:
            try:
                curses.start_color()
                curses.use_default_colors()
            except Exception:
                self.no_color = True

    def pair_for_rgb(self, rgb):
        if self.no_color:
            return 0
        fg = rgb_to_256(*rgb)
        if fg in self._pair_cache:
            return self._pair_cache[fg]
        pid = self._next_pair
        self._next_pair += 1
        # avoid exceeding COLOR_PAIRS
        try:
            maxp = curses.COLOR_PAIRS
        except Exception:
            maxp = 256
        if pid >= maxp:
            # reuse: find any
            pid = pid % (maxp - 1) + 1
        try:
            curses.init_pair(pid, fg, -1)
        except Exception:
            return 0
        self._pair_cache[fg] = pid
        return pid

    def attr(self, pair):
        if self.no_color or pair == 0:
            return 0
        return curses.color_pair(pair)


def blit(stdscr, buf, color_mgr):
    H, W = stdscr.getmaxyx()
    for y in range(min(buf.h, H)):
        row = buf.grid[y]
        for x in range(min(buf.w, W)):
            ch, pid = row[x]
            try:
                stdscr.addch(y, x, ch, color_mgr.attr(pid))
            except curses.error:
                pass
    stdscr.refresh()
