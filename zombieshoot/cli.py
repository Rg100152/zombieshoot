"""CLI entry point."""
import argparse
import os
import sys
import shutil
import json
import random

from zombieshoot import __version__


def cmd_version(args):
    print(f"zombieshoot {__version__}")


def cmd_help(args):
    print(USAGE)


USAGE = """zombieshoot <command> [options]

Commands:
  init [dir]        Scaffold a new game project (default: ./zombieshoot-game)
  run               Launch the game
  gen <asset>       Generate a sprite/map asset file
  list              List available built-in assets
  edit <file>       Open asset in $EDITOR
  doctor            Check terminal capabilities
  version           Print version
  help              Show usage

Global flags (for run):
  --fps N           Target frame rate (default 30)
  --seed N          Deterministic RNG seed
  --theme NAME      Color palette: steel, toxic, ember, mono
  --no-color        Force monochrome
  --map FILE        Map file to load
  --debug           Show FPS, entity count, hitbox overlay
"""


def cmd_doctor(args):
    import curses
    ok = True
    print("zombieshoot doctor")
    print(f"  python: {sys.version.split()[0]}")
    # curses check via a pty? Just import.
    try:
        print("  curses: import OK")
    except Exception as e:
        print(f"  curses: FAIL {e}")
        ok = False
    # colors
    try:
        def probe(s):
            print(f"  COLORS: {curses.COLORS}")
            print(f"  can_change_color: {curses.can_change_color()}")
        # need a tty; try wrapper, may fail without tty
        try:
            curses.wrapper(probe)
        except Exception as e:
            print(f"  colors: could not probe ({e}) - run in a real terminal")
    except Exception as e:
        print(f"  colors: FAIL {e}")
    # encoding
    import locale
    enc = locale.getpreferredencoding(False)
    print(f"  encoding: {enc}")
    if "UTF-8" not in enc.upper() and "UTF8" not in enc.upper():
        print("  WARNING: UTF-8 not detected; set LANG=en_US.UTF-8")
    # terminal size
    try:
        import shutil
        cols, rows = shutil.get_terminal_size()
        print(f"  terminal size: {cols}x{rows}")
        if cols < 40 or rows < 12:
            print("  WARNING: terminal smaller than 40x12")
    except Exception:
        pass
    print("  doctor: done")


def cmd_list(args):
    from zombieshoot.sprites import SpriteLibrary
    lib = SpriteLibrary()
    lib.load_from_dir("assets/sprites")
    print("Built-in sprites:")
    for name in sorted(lib.sprites.keys()):
        sp = lib.sprites[name]
        print(f"  {name}: {sp['meta']['frames']} frame(s), anchor={sp['meta']['anchor']}, speed={sp['meta']['speed']}")
    print("Maps:")
    if os.path.isdir("assets/maps"):
        for fn in sorted(os.listdir("assets/maps")):
            print(f"  {fn}")
    print("Themes: steel, toxic, ember, mono")


def cmd_gen(args):
    asset = args.asset
    os.makedirs("assets/sprites", exist_ok=True)
    from zombieshoot.sprites import SpriteLibrary
    lib = SpriteLibrary()
    lib.load_from_dir("assets/sprites")
    if asset in lib.sprites:
        # write sprite file
        sp = lib.sprites[asset]
        path = os.path.join("assets/sprites", asset + ".txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# name: {asset}\n# frames: {sp['meta']['frames']}\n# anchor: {sp['meta']['anchor']}\n# speed: {sp['meta']['speed']}\n")
            for i, fr in enumerate(sp["frames"]):
                f.write(f"=== FRAME {i} ===\n")
                for line in fr:
                    f.write(line + "\n")
        print(f"generated {path}")
        return
    if asset == "arena":
        path = "assets/arena.txt"
        os.makedirs("assets", exist_ok=True)
        content = """# name: arena
# legend: #=wall .=floor ~=water +=door X=exit
##########
#........#
#..####..#
#..#..#..#
#..#X.#..#
#..####..#
#........#
##########
"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"generated {path}")
        return
    if asset == "map":
        # generate a level map file
        n = getattr(args, "level", 1)
        from zombieshoot.mapgen import generate_level
        grid, ps, ex, w, h = generate_level(n, seed=42)
        d = "assets/maps"
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f"lvl_{n:02d}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# name: Level {n}\n# generated\n")
            for row in grid:
                f.write("".join(row) + "\n")
        print(f"generated {path}")
        return
    print(f"unknown asset: {asset}")
    print("use: zombieshoot list")


def cmd_edit(args):
    path = args.file
    editor = os.environ.get("EDITOR", "nano")
    os.system(f"{editor} {path}")


def cmd_init(args):
    d = args.dir or "zombieshoot-game"
    os.makedirs(d, exist_ok=True)
    # create tree
    subdirs = ["zombieshoot", "assets/sprites", "assets/maps", "saves"]
    for sd in subdirs:
        os.makedirs(os.path.join(d, sd), exist_ok=True)
    # copy package? We'll create minimal main.py and package init
    # Write zombieshoot package files by copying current package source if available
    src_pkg = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "zombieshoot")
    dst_pkg = os.path.join(d, "zombieshoot")
    if os.path.isdir(src_pkg):
        for fn in os.listdir(src_pkg):
            s = os.path.join(src_pkg, fn)
            if os.path.isfile(s):
                with open(s, encoding="utf-8") as f:
                    content = f.read()
                with open(os.path.join(dst_pkg, fn), "w", encoding="utf-8") as f:
                    f.write(content)
    # main.py
    with open(os.path.join(d, "main.py"), "w", encoding="utf-8") as f:
        f.write("from zombieshoot.engine import Engine\nimport argparse, sys\n\ndef main():\n    ap = argparse.ArgumentParser()\n    ap.add_argument('--fps', type=int, default=30)\n    ap.add_argument('--seed', type=int, default=None)\n    ap.add_argument('--theme', default='steel')\n    ap.add_argument('--no-color', action='store_true')\n    ap.add_argument('--debug', action='store_true')\n    ap.add_argument('--map', default=None)\n    a = ap.parse_args()\n    Engine(fps=a.fps, theme=a.theme, seed=a.seed, no_color=a.no_color, debug=a.debug, map_file=a.map).run()\n\nif __name__ == '__main__':\n    main()\n")
    # assets
    from zombieshoot.sprites import SpriteLibrary
    lib = SpriteLibrary()
    lib.ensure_files(os.path.join(d, "assets/sprites"))
    # arena
    arena = """# name: arena
# legend: #=wall .=floor ~=water +=door X=exit
##########
#........#
#..####..#
#..#..#..#
#..#X.#..#
#..####..#
#........#
##########
"""
    with open(os.path.join(d, "assets/arena.txt"), "w", encoding="utf-8") as f:
        f.write(arena)
    # themes.json
    import json
    themes = {
        "steel": {"wall": [70, 105, 140], "floor": [15, 28, 45], "player": [245, 252, 255], "enemy": [180, 60, 60], "bullet": [255, 220, 120], "hud": [180, 220, 255]},
        "toxic": {"wall": [40, 90, 40], "floor": [10, 25, 10], "player": [200, 255, 200], "enemy": [200, 80, 180], "bullet": [180, 255, 100], "hud": [150, 255, 150]},
        "ember": {"wall": [120, 40, 20], "floor": [30, 10, 5], "player": [255, 240, 200], "enemy": [255, 80, 40], "bullet": [255, 200, 80], "hud": [255, 180, 120]},
        "mono": {"wall": [120, 120, 120], "floor": [20, 20, 20], "player": [255, 255, 255], "enemy": [200, 200, 200], "bullet": [180, 180, 180], "hud": [220, 220, 220]},
    }
    with open(os.path.join(d, "assets/themes.json"), "w", encoding="utf-8") as f:
        json.dump(themes, f, indent=2)
    # __init__
    with open(os.path.join(d, "zombieshoot", "__init__.py"), "w", encoding="utf-8") as f:
        f.write('__version__ = "0.1.0"\n')
    # README
    with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
        f.write("# Zombieshoot Game\n\nRun with `python main.py` or `zombieshoot run`.\n")
    # highscore
    with open(os.path.join(d, "saves/highscore.json"), "w", encoding="utf-8") as f:
        f.write('{"highscore": 0}\n')
    print(f"scaffolded {d}")


def cmd_run(args):
    from zombieshoot.engine import Engine
    eng = Engine(fps=args.fps, theme=args.theme, seed=args.seed, no_color=args.no_color,
                 debug=args.debug, map_file=args.map)
    eng.run()


def build_parser():
    p = argparse.ArgumentParser(prog="zombieshoot", add_help=False)
    sub = p.add_subparsers(dest="command")

    p_init = sub.add_parser("init")
    p_init.add_argument("dir", nargs="?")
    p_init.set_defaults(func=cmd_init)

    p_run = sub.add_parser("run")
    p_run.add_argument("--fps", type=int, default=30)
    p_run.add_argument("--seed", type=int, default=None)
    p_run.add_argument("--theme", default="steel")
    p_run.add_argument("--no-color", action="store_true", dest="no_color")
    p_run.add_argument("--map", default=None)
    p_run.add_argument("--debug", action="store_true")
    p_run.set_defaults(func=cmd_run)

    p_gen = sub.add_parser("gen")
    p_gen.add_argument("asset")
    p_gen.add_argument("--level", type=int, default=1)
    p_gen.set_defaults(func=cmd_gen)

    p_list = sub.add_parser("list")
    p_list.set_defaults(func=cmd_list)

    p_edit = sub.add_parser("edit")
    p_edit.add_argument("file")
    p_edit.set_defaults(func=cmd_edit)

    p_doc = sub.add_parser("doctor")
    p_doc.set_defaults(func=cmd_doctor)

    p_ver = sub.add_parser("version")
    p_ver.set_defaults(func=cmd_version)

    p_help = sub.add_parser("help")
    p_help.set_defaults(func=cmd_help)

    # global flags also at top level? Support common flags passed to run via run subcommand only.
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        cmd_help(args)
        return
    if not hasattr(args, "func"):
        cmd_help(args)
        return
    args.func(args)


if __name__ == "__main__":
    main()
