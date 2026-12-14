import argparse
from zombieshoot.engine import Engine


def main():
    ap = argparse.ArgumentParser(prog="zombieshoot")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--theme", default="steel")
    ap.add_argument("--no-color", action="store_true", dest="no_color")
    ap.add_argument("--map", default=None)
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args()
    Engine(fps=args.fps, theme=args.theme, seed=args.seed, no_color=args.no_color,
           debug=args.debug, map_file=args.map).run()


if __name__ == "__main__":
    main()
