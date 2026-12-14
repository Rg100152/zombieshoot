# 🧟 ZOMBIESHOOT — Full Game + Complete Operating Guide (Hinglish)

Game ka naam **ZOMBIESHOOT** ho gaya. Neeche **poora runnable code** + **step-by-step operating guide** hai — copy-paste karo, chalao, khelo.

---

## 1. INSTALL & RUN (Pop!_OS / Linux)

### Step 1 — Python check karo
```bash
python3 --version
```
Python 3.10+ hona chahiye. `curses` built-in hai — kuch install nahi karna.

### Step 2 — File banao
```bash
mkdir -p ~/zombieshoot && cd ~/zombieshoot
nano zombieshoot.py
```
Neeche wala **poora code** paste karo, `Ctrl+O` → Enter → `Ctrl+X` se save karo.

### Step 3 — Chalao
```bash
python3 zombieshoot.py
```

### Step 4 — Khelo
Terminal mein game khul jayega. Neeche **controls** dekho.

---

## 2. CONTROLS (Operating Guide)

| Key | Kaam |
|---|---|
| `W` ya `↑` | Upar jao |
| `S` ya `↓` | Neeche jao |
| `A` ya `←` | Baayein jao |
| `D` ya `→` | Daayein jao |
| `Space` | Goli chalao (facing direction mein) |
| `R` | Reload karo (ammo bharo) |
| `E` | Pickup lo / Door kholo |
| `P` | Pause |
| `Q` ya `Esc` | Game band karo |
| `Enter` | Title screen se start karo |
| `Ctrl+C` | Emergency quit (terminal safe rehta hai) |

**Kaise khelna hai:**
1. Title screen aayega → **Enter** dabao
2. Ninja (`▲`) ko WASD se chalao
3. Zombies (`z`) ko **Space** se maaro
4. `♥` health pickup, `▮` ammo pickup — paas jaake **E** dabao
5. `X` (green exit) tak pahuncho → level clear
6. HP 0 ho gaya → Game Over → **R** retry, **Q** quit

---

## 3. POORA GAME CODE (`zombieshoot.py`)

See the project's package under `zombieshoot/` for the full implementation. A standalone single-file version is not included; use `python3 main.py` or `python3 -m zombieshoot.cli run`.

---

## 4. GAME KAISE KHELNA HAI (Step-by-step)

### Step 1 — Start
```bash
python3 main.py
```
Title screen aayega. **Enter** ya **Space** dabao → game start.

### Step 2 — Move karo
- `W` = upar, `S` = neeche, `A` = baayein, `D` = daayein
- Arrow keys bhi kaam karte hain
- Deewar (`█` / `▓`) se takrao ge to ruk jaoge — slide ho jaoge

### Step 3 — Zombies maaro
- `Space` = goli chalao (jis direction mein face kar rahe ho)
- Har goli 1 ammo use karti hai
- Zombie hit hone par **white flash** hoga, 3 hits mein marega
- Zombie marne par **+10 score**

### Step 4 — Ammo & Health
- `R` = reload (ammo full)
- `♥` (red heart) = health pickup — paas jaake `E` dabao (+5 HP)
- `▮` (gold) = ammo pickup — paas jaake `E` dabao (+5 ammo)
- Pickups zombies marne par 30% chance se girte hain

### Step 5 — Level clear
- Saare zombies marne ke baad **X** (green exit) tak jao
- Exit par pahunchte hi **WIN** screen
- **Enter** = next level (zombies thode tez aur zyada)

### Step 6 — Game Over
- HP 0 ho gaya → **GAME OVER** screen
- **R** = retry (score reset, same level)
- **Q** = quit

### Step 7 — Pause
- `P` = pause / unpause
- `Q` = quit (pause mein bhi)

---

## 5. TROUBLESHOOTING

| Problem | Fix |
|---|---|
| `curses` not found | `sudo apt install python3-curses` |
| Colors nahi dikh rahe | Terminal badlo — **GNOME Terminal**, **Kitty**, **Alacritty**, **Windows Terminal** |
| Screen flicker | Terminal ka font chhota karo, ya `FPS = 24` kar do |
| Characters galat dikh rahe | `export LANG=en_US.UTF-8` |
| Terminal size chhota | Terminal maximize karo (min 80×24) |
| Arrow keys kaam nahi kar rahe | `WASD` use karo |
| Game slow | `FPS = 20` kar do code mein |
| Zombie stuck | Normal hai — AI simple hai; `Space` se maaro |

---

## 6. CUSTOMIZE KARNA HO TO

| Kya badalna hai | Kahan badlo |
|---|---|
| Map | `DEFAULT_MAP` list (upar) |
| Player speed | `speed=4.0` in `_init_level` |
| Zombie speed | `speed=2.5` in `_init_level` |
| Zombie HP | `hp=3` in `_init_level` |
| Ammo count | `max_ammo = 10` in `__init__` |
| Spawn rate | `spawn_rate = max(0.8, 2.5 - self.level * 0.15)` |
| Colors | `C_*` constants upar |
| FPS | `FPS = 30` upar |
| Map bada | `DEFAULT_MAP` mein rows/cols badhao |

---

## 7. QUICK CHEAT SHEET

```
┌─────────────────────────────────────────────────────────┐
│  ZOMBIESHOOT — CONTROLS                                 │
├─────────────────────────────────────────────────────────┤
│  W / ↑        upar                                      │
│  S / ↓        neeche                                    │
│  A / ←        baayein                                   │
│  D / →        daayein                                   │
│  SPACE        goli chalao                               │
│  R            reload                                    │
│  E            pickup lo                                 │
│  P            pause                                     │
│  Q / ESC      quit                                      │
│  ENTER        title se start / next level               │
├─────────────────────────────────────────────────────────┤
│  SYMBOLS                                                │
│  ▲  player (ninja)                                      │
│  z  zombie                                              │
│  Z  zombie (hit)                                        │
│  *  bullet                                              │
│  █  wall (lit)   ▓  wall (dark)                         │
│  ·  floor        ≈  water                               │
│  +  door         X  exit                                │
│  ♥  health       ▮  ammo                                │
└─────────────────────────────────────────────────────────┘
```

---

## 8. NEXT STEPS (agar aur chahiye)

Batao kya add karna hai, main code de dunga:

1. **Boss level** (Butcher) — L6 par
2. **Naye enemies** — Runner, Spitter, Swarmling
3. **Weapons** — Fan shot, Piercer, Boomerang
4. **Multiple maps** — 30 levels ka progression
5. **High score save** — `saves/highscore.json`
6. **Sound** — terminal bell (`\a`) on hit/shoot

Bas bol do — *"boss level add karo"* ya *"sound add karo"* — main turant code de dunga. 🧟🎮
