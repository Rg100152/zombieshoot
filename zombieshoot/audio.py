"""Optional terminal audio (bell)."""
import sys


def beep():
    try:
        sys.stdout.write("\a")
        sys.stdout.flush()
    except Exception:
        pass


def play(event):
    if event in ("shoot", "hit", "death", "pickup"):
        beep()
