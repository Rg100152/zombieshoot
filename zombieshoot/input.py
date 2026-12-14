"""Non-blocking key handling."""
import curses


class Input:
    def __init__(self):
        self.keys_down = set()
        self.keys_pressed = set()  # just pressed this frame
        self.quit = False
        self.pause = False

    def poll(self, stdscr):
        self.keys_pressed.clear()
        while True:
            try:
                ch = stdscr.getch()
            except Exception:
                break
            if ch == -1:
                break
            self.keys_pressed.add(ch)
            if ch in (ord("q"), ord("Q"), 27):
                self.quit = True
            if ch == ord("p") or ch == ord("P"):
                self.pause = not self.pause
            # also track held via nodelay? We drain all; for movement we check pressed+held approximation
            self.keys_down.add(ch)
        # decay: keep keys_down for a few frames? We'll just use keys_pressed for movement too (responsive)
        # Actually for smooth movement, treat movement keys as held if pressed recently.
        # We'll maintain held set cleared each frame then re-added from pressed? Simpler: movement uses keys_pressed membership updated by also checking getch loop above already captured.
        # To support holding, we re-poll not possible; instead we track last seen frame. Simpler approach: movement based on keys_pressed only would be jerky.
        # Use a held dict with timestamps.
        pass

    def is_down(self, ch):
        return ch in self.keys_down

    def pressed(self, ch):
        return ch in self.keys_pressed


# Better: a stateful input that tracks held keys with frame timestamps.
class InputState:
    def __init__(self):
        self.held = {}  # key -> last frame seen
        self.pressed = set()
        self.quit = False
        self.pause_toggle = False
        self.frame = 0

    def poll(self, stdscr):
        self.frame += 1
        self.pressed.clear()
        self.pause_toggle = False
        while True:
            try:
                ch = stdscr.getch()
            except Exception:
                break
            if ch == -1:
                break
            self.pressed.add(ch)
            self.held[ch] = self.frame
            if ch in (ord("q"), ord("Q"), 27):
                self.quit = True
            if ch == ord("p") or ch == ord("P"):
                self.pause_toggle = True
        # expire held keys not seen for 2 frames (key repeat / release approx)
        expired = [k for k, f in self.held.items() if self.frame - f > 2]
        for k in expired:
            del self.held[k]

    def down(self, ch):
        return ch in self.held

    def just(self, ch):
        return ch in self.pressed


KEY_UP = (ord("w"), ord("W"), curses.KEY_UP)
KEY_DOWN = (ord("s"), ord("S"), curses.KEY_DOWN)
KEY_LEFT = (ord("a"), ord("A"), curses.KEY_LEFT)
KEY_RIGHT = (ord("d"), ord("D"), curses.KEY_RIGHT)
