"""ASCII sprite loader + animation frames."""
import os


def parse_sprite(text):
    """Parse a sprite file's text. Returns dict with metadata and frames (list of list of str)."""
    meta = {"name": "unknown", "frames": 1, "anchor": "center", "speed": 1.0}
    frames = []
    current = None
    for line in text.splitlines():
        s = line.rstrip("\n")
        if s.strip().startswith("#"):
            # metadata
            parts = s.strip().lstrip("#").strip()
            if ":" in parts:
                k, v = parts.split(":", 1)
                k = k.strip().lower()
                v = v.strip()
                if k in ("name", "anchor"):
                    meta[k] = v
                elif k == "frames":
                    meta[k] = int(v)
                elif k == "speed":
                    meta[k] = float(v)
            continue
        if s.strip().startswith("=== FRAME"):
            if current is not None:
                frames.append(current)
            current = []
            continue
        if current is not None:
            current.append(s)
    if current is not None:
        frames.append(current)
    # strip trailing empty lines in each frame
    cleaned = []
    for f in frames:
        while f and f[-1].strip() == "":
            f.pop()
        # pad to uniform width
        w = max((len(l) for l in f), default=0)
        f = [l.ljust(w) for l in f]
        cleaned.append(f)
    if not cleaned:
        cleaned = [["?"]]
    # normalize frame count
    meta["frames"] = len(cleaned)
    return {"meta": meta, "frames": cleaned}


def load_sprite(path):
    with open(path, encoding="utf-8") as fh:
        return parse_sprite(fh.read())


def sprite_size(sprite):
    f = sprite["frames"][0]
    h = len(f)
    w = len(f[0]) if f else 0
    return w, h


def anchor_offset(sprite, anchor=None):
    if anchor is None:
        anchor = sprite["meta"].get("anchor", "center")
    w, h = sprite_size(sprite)
    if anchor == "center":
        return w // 2, h // 2
    if anchor == "top-left":
        return 0, 0
    if anchor == "bottom-center":
        return w // 2, h - 1
    return w // 2, h // 2


class SpriteLibrary:
    def __init__(self, base_dir="assets/sprites"):
        self.base_dir = base_dir
        self.sprites = {}
        self._load_builtin()

    def _load_builtin(self):
        builtins = {
            "player": """# name: player
# frames: 2
# anchor: center
# speed: 4.0
=== FRAME 0 ===
  (•_•)
  /|▄|\\
  / \\
=== FRAME 1 ===
  (•_•)
  /|▄|\\
  / \\
""",
            "zombie": """# name: zombie
# frames: 2
# anchor: center
# speed: 2.5
=== FRAME 0 ===
  zZ
 /||\\
 /  \\
=== FRAME 1 ===
   zZ
  \\||/
  /  \\
""",
            "crawler": """# name: crawler
# frames: 2
# anchor: center
# speed: 4.0
=== FRAME 0 ===
  cC
 /__\\
=== FRAME 1 ===
  cC
 \\__/
""",
            "runner": """# name: runner
# frames: 2
# anchor: center
# speed: 6.0
=== FRAME 0 ===
  rR
 /||\\
 //\\\\
=== FRAME 1 ===
  rR
 \\||/
 \\\\//
""",
            "spitter": """# name: spitter
# frames: 2
# anchor: center
# speed: 2.0
=== FRAME 0 ===
  sS
 (  )
 /||\\
=== FRAME 1 ===
  sS
 (oo)
 /||\\
""",
            "swarmling": """# name: swarmling
# frames: 1
# anchor: center
# speed: 5.0
=== FRAME 0 ===
 *
""",
            "turret": """# name: turret
# frames: 1
# anchor: center
# speed: 0.0
=== FRAME 0 ===
 [T]
""",
            "bullet": """# name: bullet
# frames: 1
# anchor: center
# speed: 20.0
=== FRAME 0 ===
 -
""",
            "explosion": """# name: explosion
# frames: 3
# anchor: center
# speed: 1.0
=== FRAME 0 ===
 \\|/
-*-
 /|\\
=== FRAME 1 ===
  *
 * *
  *
=== FRAME 2 ===
  .
""",
            "enforcer": """# name: enforcer
# frames: 2
# anchor: center
# speed: 2.0
=== FRAME 0 ===
 [E]
/||\\
=== FRAME 1 ===
 [E]
\\||/
""",
        }
        for name, txt in builtins.items():
            self.sprites[name] = parse_sprite(txt)

    def load_from_dir(self, d):
        if not os.path.isdir(d):
            return
        for fn in os.listdir(d):
            if fn.endswith(".txt"):
                path = os.path.join(d, fn)
                sp = load_sprite(path)
                name = sp["meta"].get("name", fn.replace(".txt", ""))
                self.sprites[name] = sp

    def get(self, name):
        return self.sprites.get(name, self.sprites.get("zombie"))

    def ensure_files(self, d):
        os.makedirs(d, exist_ok=True)
        # write builtins if not present
        for name in ("player", "zombie", "bullet", "explosion"):
            p = os.path.join(d, name + ".txt")
            if not os.path.exists(p):
                sp = self.get(name)
                # reconstruct text minimal
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(f"# name: {name}\n# frames: {sp['meta']['frames']}\n# anchor: {sp['meta']['anchor']}\n# speed: {sp['meta']['speed']}\n")
                    for i, fr in enumerate(sp["frames"]):
                        fh.write(f"=== FRAME {i} ===\n")
                        for line in fr:
                            fh.write(line + "\n")
