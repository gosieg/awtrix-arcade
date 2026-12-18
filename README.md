# AWTRIX 52×16 Puzzle Arcade

A 5-in-1 puzzle arcade for **AWTRIX NG** (Ulanzi TC002 52×16 & TC001 32×8) with an on-device **Berry script** ([`berry/awtrix_arcade.be`](berry/awtrix_arcade.be)) and an optional Python MQTT host.

**[Play the Live Interactive Web Preview →](https://gosieg.github.io/awtrix-arcade/)**

### Games Included

| Game | Preview | Controls |
| :--- | :---: | :--- |
| **Simon** | ![Simon](docs/assets/simon.gif) | 4-pad D-Pad or 3-button clock mode (`<`, `O`, `>`) |
| **Sideways Tetris** | ![Sideways Tetris](docs/assets/tetris.gif) | `Up`/`Down` steer, `A`/`O` rotate, `Left` drop, `B` slam |
| **Puzzle Snake** | ![Puzzle Snake](docs/assets/snake.gif) | Auto-moving 36×16 maze; D-Pad to steer |
| **Mastermind** | ![Mastermind](docs/assets/mastermind.gif) | `Up`/`Down` slot, `L`/`R` color, `A` submit (also 3-button) |
| **Binary Lockpick** | ![Binary Lockpick](docs/assets/lockpick.gif) | `L`/`R` rotate, `Up` XOR, `Down`/`O` invert, `A`/`>` flip bit 0 |

## On-Device AWTRIX NG Install (Recommended)

Upload `berry/awtrix_arcade.be` directly to your AWTRIX NG clock via HTTP API:

```bash
curl -X PUT -H "Content-Type: text/plain" \
  --data-binary @berry/awtrix_arcade.be \
  http://<clock-ip>/api/v1/apps/script/Arcade
```

Or paste [`berry/awtrix_arcade.be`](berry/awtrix_arcade.be) in the AWTRIX NG Web UI under **Scripts → `+` → Save**.

### Clock Top 3 Buttons (`<`, `O`, `>`)
- **Return to Launcher Menu:** Press **`<` + `>`** together, or **hold `O` for ~1.2s**.

## Python Host (Optional)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export AWTRIX_MQTT_HOST=192.168.1.50
export AWTRIX_PREFIX=awtrix
python main.py
```

## Input Sources

### 1. 8BitDo Controller (Raspberry Pi)
Pair the 8BitDo over Bluetooth or plug it in via USB. `evdev_input.py` automatically discovers devices matching `8bitdo`, `flirc`, `gamepad`, or `controller`.
- **D-Pad**: Move / Steer / Cycle
- **A / B**: Action / Rotate / Undo
- **Start / Select**: Return to game launcher

### 2. Harmony Remote (via Home Assistant MQTT or Flirc)
- **Home Assistant**: Map Harmony remote button events to publish `UP`, `DOWN`, `LEFT`, `RIGHT`, `A`, `B`, `MENU`, or `EXIT` to `awtrix_arcade/input`.
- **Flirc USB**: Works out-of-the-box on Raspberry Pi via `evdev` (arrow keys + Enter/Esc).

### 3. AWTRIX Top 3 Physical Buttons (`<`, `O`, `>`)
Subscribed automatically via `<prefix>/stats/+` and `<prefix>/state/buttons/+`:
- **Launcher**: `<` / `>` switches games, `O` launches.
- **Simon**: 3-pad mode (`<` Red, `O` Green, `>` Blue).
- **Sideways Tetris**: `<` Up, `>` Down, `O` Rotate.
- **Mastermind**: `<` / `>` cycles color, `O` advances slot (and submits after slot 4).
- **Binary Lockpick**: `<` Rotate Left, `>` Flip Bit 0, `O` Invert.
