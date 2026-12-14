# Contributing to Zombieshoot

Thanks for your interest.

## Setup

```bash
git clone https://github.com/Rg100152/zombieshoot.git
cd zombieshoot
python3 main.py
```

## Guidelines

- Keep zero external runtime dependencies (Python stdlib only).
- Run `python3 -m compileall -q .` before submitting.
- Keep terminal cleanup safe (curses wrapper, signal handlers).
- Use UTF-8 and handle resize.

## Pull requests

Open a PR against `main`. Describe what changed and how you tested it.
