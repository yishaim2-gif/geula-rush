# Geula Rush: Erev Shabbat

A lively, humorous, family-friendly, and respectful open-world top-down 2D driving game inspired by classic GTA, set in an ultra-Orthodox (Haredi) neighborhood inspired by **Geula, Jerusalem** and **Bnei Brak**.

All graphics and sound effects are generated procedurally in **Python + Pygame** — **zero external asset files required**, so it runs out of the box and compiles cleanly into a single standalone `.exe`.

---

## Quick Start (Run from Source)

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
python main.py
```

---

## Highlights & Neighborhood Features

- **Respectful, Authentic Characters:** Haredi men in black suits, white shirts, and black fedora hats, festive fur shtreimels, or knitted kippahs; Haredi women depicted with full modesty (long skirts, long-sleeved tops, and tichels / berets / neat sheitels) walking, shopping, or pushing strollers; plus playful neighborhood children.
- **Iconic Streets & Landmarks:** Narrow alleys draped with swaying colorful laundry, Jerusalem stone buildings with rooftop solar water heaters (*dudei shemesh*), **Zalman's Bakery** (*Challah • Kugel • Rugelach & Rugs*), **Beit Midrash Or Shalom**, **Shtiebel Ha'Giv'a**, **Avi's Falafel**, **Goldy's Kugel**, **Gemach Chesed Le'Avraham**, **Kikar Shabbat Square** fountain, **Borsalino Palace**, **Geula Rugs**, bus stops, crosswalks, speed bumps (*bamperim*), legal blue-white parking bays, and red-white no-parking curbs.
- **5 Driveable Vehicles:**
  - **Mazda 5 Family Minivan** (balanced, seats 6, roof rack holds Gemach chairs!)
  - **Turbo E-Bike** (super agile through narrow alleys!)
  - **Bakery Delivery Van** (sturdy cargo hauler)
  - **Line 402 City Bus** (huge, deep air-horn, pauses at bus stops!)
  - **Geula Old Taxi** (fast turning with iconic yellow rooftop sign!)
- **Non-Violent Humor & Slapstick:** Pedestrians never get hurt—they hop politely out of the way with funny comments (`"Oy vey, slow down!"`, `"Careful, the kugel!"`).
- **Shkoyach / Shailah Attention System:** Park illegally on red-white curbs or bus stops, bump traffic, or speed too fast, and local neighborhood wardens & a municipal inspector van pursue you with flashing lights and a megaphone asking you to move your car! Park cleanly inside blue-white bays to earn **+25 Shkoyach** neat-parking bonuses.

---

## Missions

1. **Erev Shabbat Rush (`[1]` / Zalman's Bakery beacon):** Load hot Challah & kugel and deliver to the **Cohen**, **Levy**, and **Goldstein** families before the Shabbat siren sounds.
2. **The Minyan Run (`[2]` / Beit Midrash beacon):** Grab a multi-seat vehicle (Minivan, Taxi, Van, or Bus), pick up **Yossi**, **Mendel**, and **Chaim**, and rush to **Beit Midrash Or Shalom** before prayer starts.
3. **Gemach Delivery (`[3]` / Gemach Chesed beacon):** Load **6 chairs & 2 folding tables** onto a Minivan, Van, or Bus roof rack and drive smoothly across town to **Shtiebel Ha'Giv'a**—sharp turns, hard braking, collisions, and speed bumps shake items off!

---

## Controls

| Key | Action |
|---|---|
| `W A S D` / `Arrow Keys` | Walk (on foot) / Drive & steer (in vehicle) |
| `E` / `F` / `Enter` | Enter or exit nearest vehicle |
| `H` | Friendly horn (unique sound per vehicle; waves friends & clears paths!) |
| `Space` | Handbrake (driving) / Polite jog (on foot) |
| `1` / `2` / `3` | Quick-start Challah Rush / Minyan Run / Gemach Delivery |
| `P` / `Esc` | Pause menu |
| `M` | Toggle procedural audio & melody |

---

## Compile to a Standalone Windows `.exe` (PyInstaller)

> **Important:** PyInstaller builds executables for the operating system it runs on. Run the steps below **on Windows** (or on a Windows GitHub Actions runner) to produce `dist\GeulaRush.exe`.

### Option A — One-Click Batch Script (Windows)
Double-click `build_windows.bat`, or run in Command Prompt:
```bat
build_windows.bat
```

### Option B — PowerShell Script (Windows)
```powershell
.\build_windows.ps1
```

### Option C — Manual Step-by-Step PyInstaller Command
```bat
REM 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate

REM 2. Install Pygame and PyInstaller
pip install --upgrade pip
pip install pygame pyinstaller

REM 3. Compile into a single standalone windowed EXE
pyinstaller --noconfirm --clean --onefile --windowed --name "GeulaRush" --paths "." --collect-submodules src main.py
```

The standalone executable will be generated at:
```text
dist\GeulaRush.exe
```

You can copy `GeulaRush.exe` to any Windows PC and run it directly — no Python installation, DLLs, or extra image/audio folders required.
*(Optional tip: to attach a custom icon, add `--icon=icon.ico` to the PyInstaller command.)*
