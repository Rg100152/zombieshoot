# 🧟 Zombieshoot — Terminal Dungeon Shooter

![Zombieshoot banner](assets/banner.jpg)

A top-down ASCII dungeon shooter for the terminal, built with Python and curses. Zero external dependencies.

[![Website](https://img.shields.io/badge/website-live-39ff7a)](https://rg100152.github.io/zombieshoot/)
[![Repo](https://img.shields.io/badge/github-zombieshoot-181717?logo=github)](https://github.com/Rg100152/zombieshoot)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python)](https://www.python.org/)

## Logo

```
Z O M B I E S H O O T
```

## Run

```bash
python3 main.py
python3 main.py --theme toxic --debug
python3 -m zombieshoot.cli run --fps 30
```

## Features

- Top-down ASCII dungeon shooter in the terminal
- WASD / arrow keys movement, Space to shoot, R to reload, E to interact
- Waves of zombies that get faster and more numerous
- Procedural maps from a seed (`--seed`)
- Themes: steel, toxic, ember, mono
- Debug mode with FPS, entity count, hitbox overlay
- High score saved to `saves/highscore.json`
- `zombieshoot init` scaffolds a new project

## CLI

```bash
zombieshoot init [dir]      Scaffold a new project
zombieshoot run            Launch the game
zombieshoot gen <asset>    Generate a sprite/map asset file
zombieshoot list           List built-in assets
zombieshoot edit <file>    Open asset in $EDITOR
zombieshoot doctor         Check terminal capabilities
zombieshoot version        Print version
zombieshoot help           Show usage
```

Global flags (for `run`): `--fps`, `--seed`, `--theme`, `--no-color`, `--map`, `--debug`.

## Controls

| Key | Action |
|---|---|
| W / ↑ | Move up |
| S / ↓ | Move down |
| A / ← | Move left |
| D / → | Move right |
| Space | Shoot (facing direction) |
| R | Reload |
| E | Pick up / open door |
| P | Pause |
| Q / Esc | Quit |
| Enter | Start / next level |

## Screenshots

Title screen:

```
        Z O M B I E S H O O T

        Terminal Dungeon Shooter

        Press ENTER to start
```

Gameplay:

```
HP 100/100  Ammo 8/10  Score 120  Lvl 3
##########
#........#
#..####..#
#..#z.#..#   ▲
#..#X.#..#   *
#..####..#
#........#
##########
```

Game Over:

```
           G A M E   O V E R

           Score: 340
           High:  520

           R = retry    Q = quit
```

## Symbols

| Symbol | Meaning |
|---|---|
| ▲ | player (ninja) |
| z / Z | zombie / zombie (hit) |
| * | bullet |
| █ / ▓ | wall (lit / dark) |
| · | floor |
| ≈ | water |
| + | door |
| X | exit |
| ♥ | health |
| ▮ | ammo |

## Install

```bash
git clone https://github.com/Rg100152/zombieshoot.git
cd zombieshoot
python3 main.py
```

Python 3.10+. curses is built in. Nothing to install.

## Troubleshooting

| Problem | Fix |
|---|---|
| curses not found | `sudo apt install python3-curses` |
| No colors | Use GNOME Terminal, Kitty, Alacritty, or Windows Terminal |
| Wrong characters | `export LANG=en_US.UTF-8` |
| Terminal too small | Maximize (min 40x12, 80x24 recommended) |

## Website

Full guide, commands, controls, and cheat sheet: https://rg100152.github.io/zombieshoot/

## Operating Guide

See [OPERATING_GUIDE.md](OPERATING_GUIDE.md) for the full guide.
