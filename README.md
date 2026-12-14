# Zombieshoot — Terminal Dungeon Shooter

A top-down ASCII dungeon shooter for the terminal, built with Python and curses.

## Run

```
python3 main.py
python3 main.py --theme toxic --debug
python3 -m zombieshoot.cli run --fps 30
```

## CLI

```
zombieshoot init [dir]      Scaffold a new project
zombieshoot run            Launch the game
zombieshoot gen <asset>    Generate an asset (player, zombie, arena, map)
zombieshoot list           List built-in assets
zombieshoot doctor         Check terminal capabilities
zombieshoot version        Print version
```

Controls: WASD/arrows move, Space shoot, R reload, E interact, P pause, Q quit.
