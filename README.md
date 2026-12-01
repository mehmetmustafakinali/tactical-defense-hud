<div align="center">

# 🎯 AEGIS-7 // Tactical Defense & Arduino Radar HUD
### Autonomous Ultrasonic Radar Turret, FastAPI WebSocket Telemetry Bridge & Military-Grade Web Command Center

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI + WebSocket](https://img.shields.io/badge/Backend-FastAPI%20%2B%20WebSocket-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Arduino UNO](https://img.shields.io/badge/Hardware-Arduino%20UNO-00979D.svg?logo=arduino&logoColor=white)](arduino_radar/arduino_radar.ino)
[![Simulation Ready](https://img.shields.io/badge/Simulation-Zero%20Hardware%20Ready-00ff96.svg)](#-quick-start)
[![GitHub Stars](https://img.shields.io/github/stars/mehmetmustafakinali/tactical-defense-hud?style=social)](https://github.com/mehmetmustafakinali/tactical-defense-hud)

**Turn an Arduino UNO ultrasonic turret into a real-time military command center.** AEGIS-7 fuses a dual-axis stepper/servo sonar rig with a sub-millisecond FastAPI WebSocket telemetry server, phosphor-afterglow HTML5 Canvas radar, autonomous missile engagement logic, and a 100% procedural Web Audio API sound engine — with a built-in simulation mode that runs out of the box even without hardware.

[Hardware & Showcase](#-hardware--live-showcase) • [Features](#-key-features) • [Architecture](#-system-architecture) • [Pin Mapping](#-hardware--pin-mapping) • [Quick Start](#-quick-start) • [Protocol](#-serial--websocket-protocol) • [Türkçe Özet](#-türkçe-özet)

<br/>

<img src="assets/hud-radar.png" alt="AEGIS-7 Tactical Defense HUD — Emerald Sector Scan" width="100%" />

</div>

---

## 🛠️ Hardware & Live Showcase

<div align="center">

| Live Command Center & USB Serial Turret | Arduino UNO Prototype Circuit |
| :---: | :---: |
| <img src="assets/live-setup.jpg" alt="Live Desk Setup — Laptop HUD + Arduino Radar" width="100%" /> | <img src="assets/hardware-circuit.jpg" alt="Arduino UNO Circuit — HC-SR04, 28BYJ-48, SG90, Joystick" width="100%" /> |
| *Real-time telemetry streaming from Arduino UNO (`9600 Baud`) to the AEGIS-7 HUD over FastAPI WebSockets* | *HC-SR04 sonar, 28BYJ-48 pan stepper + ULN2003 driver, SG90 tilt servo, KY-023 analog joystick & piezo buzzer* |

<br/>

### 🚨 DEFCON Critical — Autonomous Target Lock & Missile Salvo

<img src="assets/hud-engagement.png" alt="AEGIS-7 DEFCON Critical Target Lock & Missile Engagement" width="100%" />

</div>

---

## ✨ Key Features

* **🛰️ Dual-Mode Physical Radar Turret (`AUTO` / `MANUAL`):**
  * **Autonomous Mode:** Sweeps a `0°–180°` sector via a 28BYJ-48 stepper motor (`2048 steps/rev`), continuously measuring range with an HC-SR04 ultrasonic sensor, classifying threats across 4 tiers, and automatically halting & tilting the SG90 servo (`30° → 150°`) to lock onto critical targets.
  * **Manual Override:** Seamlessly switch modes via the physical push button (`D2`), web UI, or keyboard (`M`). Drive pan/tilt manually using the KY-023 analog joystick (`A0`/`A1`) + trigger button (`D7`) or directly from the browser.
* **🖥️ Zero-Dependency Military Canvas HUD (`index.html`):**
  * Single-file vanilla HTML5/CSS3/Canvas interface — zero frontend frameworks or build steps required.
  * Animated `AEGIS BIOS v7.4.1` boot sequence, 180° polar sonar display with phosphor afterglow, persistent target tracking (`TGT-01`, approach/retreat vectors), dual-axis Pan/Tilt turret schematics, 15-second live distance oscilloscope, radial telemetry gauges, and color-coded tactical event logs.
* **🚀 Autonomous Engagement Engine:**
  * Sustaining a close-range threat triggers a `2.2s` siren lock warning followed by automated guided missile salvos on the radar canvas (complete with ballistic trajectories, screen shake, debris particles, and hit confirmation) until the sector clears.
* **🔊 100% Procedural Web Audio API Sound Engine:**
  * Zero external `.mp3` or `.wav` assets. Synthesizes sonar pings (pitch-modulated by target distance), 3-stage LFO air-raid/combat sirens with waveshaper megaphone distortion, klaxon & brass horns, stereo-panned Doppler rocket launches, multi-layered sub-bass explosions, and hangar convolution reverb in real time.
* **⚡ Resilient FastAPI + PySerial Bridge (`server.py`):**
  * Non-blocking async telemetry loop with automatic USB serial reconnection, multi-client WebSocket broadcasting (`/ws`), REST status inspection (`/api/status`), and backward compatibility with 5-field CSV, legacy 2-field CSV (`angle,distance`), and JSON serial payloads.
* **🧪 Hardware-Free Simulation Mode:**
  * No Arduino on hand? Flip the **Simulation Mode** switch (`S`) — or simply open `index.html` directly in any browser — to spawn synthetic drifting targets with hit-points and test every HUD, audio, and missile mechanic immediately.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    subgraph HW["🔧 Arduino UNO Turret"]
        SONAR["HC-SR04 Sonar<br/>(Trig D3 / Echo D5)"]
        STEP["28BYJ-48 + ULN2003<br/>(Pan Stepper D8–D11)"]
        SERVO["SG90 Micro Servo<br/>(Tilt D6)"]
        INPUT["KY-023 Joystick (A0, A1, D7)<br/>+ Mode Button (D2)"]
        BUZZ["Piezo Buzzer<br/>(Acoustic Alert D4)"]
    end

    subgraph SRV["🐍 Python Backend (server.py)"]
        SER["PySerial Auto-Reconnect<br/>+ Protocol Parser"]
        SIM["Synthetic Target &<br/>Ballistics Simulator"]
        WS["FastAPI + Uvicorn<br/>WebSocket Hub (/ws)"]
    end

    subgraph UI["🖥️ AEGIS-7 Web HUD (index.html)"]
        RADAR["Polar Sonar Canvas<br/>+ 15s Oscilloscope"]
        TURRET["Dual-Axis Turret View<br/>+ Telemetry Gauges"]
        AUDIO["Procedural Web Audio<br/>Synthesizer & Reverb"]
        ENGAGE["DEFCON Classifier &<br/>Auto-Engagement"]
    end

    SONAR & INPUT --> SER
    SER <-->|"USB Serial @ 9600 Baud<br/>CSV Telemetry & Commands"| STEP & SERVO & BUZZ
    SIM -.->|"Fallback / Sim Toggle"| WS
    SER <--> WS
    WS <-->|"JSON over WebSocket<br/>~20–28 pkt/s"| RADAR & TURRET & AUDIO & ENGAGE
```

---

## 🚨 4-Tier DEFCON & Threat Classification

Both the Arduino firmware and Web HUD classify ultrasonic contacts in real time (critical threshold dynamically adjustable between `10–40 cm` from the HUD slider):

| Level | Status | Range Band | Hardware Turret Action | HUD & Acoustic Response |
| :---: | :--- | :---: | :--- | :--- |
| **`0`** | 🟢 **SECTOR CLEAR** | `> 50 cm` | Continuous `0°–180°` stepper sweep, servo at `30°` | Emerald theme, ambient sonar ping |
| **`1`** | 🟡 **CAUTION (UNKNOWN)** | `35 – 50 cm` | Sweep continues, contact logged | Amber theme, `TGT-xx` tracker + slow LFO wail siren |
| **`2`** | 🟠 **DANGER (APPROACHING)** | `alarm_dist – 35 cm` | Sweep continues + `1350 Hz` proximity pulse | Orange theme, air-raid wail + `2.2s` auto-fire countdown |
| **`3`** | 🔴 **CRITICAL (LOCKED)** | `< alarm_dist` *(default `20 cm`)* or `FIRE` | **Turret halts**, servo locks to `150°`, `2000 Hz` alarm / laser SFX | Crimson glitch HUD, klaxon + brass horn, autonomous missile salvo |

---

## 🔌 Hardware & Pin Mapping

### Bill of Materials (BOM)

* **1×** Arduino UNO (or Nano / Mega compatible board)
* **1×** HC-SR04 Ultrasonic Distance Sensor
* **1×** 28BYJ-48 5V Stepper Motor + **ULN2003** Driver Board
* **1×** SG90 Micro Servo Motor (Tilt / Lock mechanism)
* **1×** KY-023 Dual-Axis Analog Joystick Module
* **1×** Tactile Push Button (Mode switcher)
* **1×** Active/Passive Piezo Buzzer
* Breadboard & jumper wires

### Arduino UNO Pinout (`arduino_radar/arduino_radar.ino`)

| Component | Signal | Arduino Pin | Notes |
| :--- | :--- | :---: | :--- |
| **Mode Push Button** | Toggle `AUTO` / `MANUAL` | `D2` | Configured as `INPUT_PULLUP` (`200 ms` debounce) |
| **HC-SR04 Sonar** | `TRIG` | `D3` | `10 µs` trigger pulse |
| **Piezo Buzzer** | `IO / +` | `D4` | Mode chimes, proximity alerts & laser fire synthesis |
| **HC-SR04 Sonar** | `ECHO` | `D5` | `15 ms` non-stalling `pulseIn` timeout (~`200 cm` max) |
| **SG90 Micro Servo** | `PWM` | `D6` | `30°` nominal scan, `150°` target lock, `20°–160°` manual tilt |
| **KY-023 Joystick** | `SW` (Push Button) | `D7` | `INPUT_PULLUP` — triggers manual lock & fire |
| **ULN2003 Stepper Driver** | `IN1, IN2, IN3, IN4` | `D8, D9, D10, D11` | Initialized as `Stepper(2048, 8, 10, 9, 11)` for proper coil phase order |
| **KY-023 Joystick** | `VRx` (Horizontal) | `A0` | Manual stepper pan (`< 380` Left, `> 640` Right) |
| **KY-023 Joystick** | `VRy` (Vertical) | `A1` | Mapped proportionally to SG90 tilt angle (`20°–160°`) |

---

## 🚀 Quick Start

### Option A — Instant Demo (No Arduino Required)

You can experience the entire HUD, synthetic targets, missile salvos, and procedural audio engine without any hardware:

```bash
# 1. Clone the repository
git clone https://github.com/mehmetmustafakinali/tactical-defense-hud.git
cd tactical-defense-hud

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Start the command server
python server.py
```

Open **`http://localhost:8000`**, press **`Enter`** on the boot screen, and toggle **Simulation Mode** (`S` key or bottom-left switch).
*(Tip: Opening `index.html` directly in a browser via `file://` also activates a standalone client-side simulation automatically.)*

### Option B — Full Arduino Hardware Deployment

1. **Flash the Firmware:**
   * Open [`arduino_radar/arduino_radar.ino`](arduino_radar/arduino_radar.ino) in **Arduino IDE**.
   * Verify wiring matches the [Pin Mapping](#-hardware--pin-mapping) table (`Servo.h` and `Stepper.h` are built into Arduino IDE).
   * Select **Arduino UNO** and your COM port (e.g., `COM7` on Windows or `/dev/ttyACM0` on Linux), then click **Upload**. *(Close the Arduino Serial Monitor afterward so Python can claim the port.)*
2. **Launch the Telemetry Server:**
   ```powershell
   # Windows PowerShell (default port is COM7 @ 9600 baud)
   $env:RADAR_PORT="COM7"
   $env:RADAR_BAUD="9600"
   python server.py
   ```
   ```bash
   # Linux / macOS
   RADAR_PORT=/dev/ttyACM0 RADAR_BAUD=9600 python server.py
   ```
3. Navigate to **`http://localhost:8000`** — the top-right badge will turn green (`COM7 // BAĞLI`) as live ultrasonic sweeps stream into the radar.

---

## ⌨️ Keyboard Shortcuts

| Key | Action |
| :---: | :--- |
| <kbd>Enter</kbd> / <kbd>Space</kbd> *(Boot)* | Initialize Web Audio context & enter the AEGIS-7 Command Center |
| <kbd>Space</kbd> | Manual target lock & guided missile fire (`FIRE`) |
| <kbd>M</kbd> | Toggle turret mode between `AUTO` and `MANUAL` |
| <kbd>←</kbd> / <kbd>→</kbd> | Step turret left (`PAN:LEFT`) / right (`PAN:RIGHT`) — switches to `MANUAL` |
| <kbd>S</kbd> | Toggle synthetic **Simulation Mode** on/off |

---

## 📡 Serial & WebSocket Protocol

### 1. Serial Telemetry (`Arduino → PC`, `9600 Baud`)

Each sweep cycle emits a newline-terminated CSV frame every `~40 ms`:

```text
ANGLE,DISTANCE_CM,MODE,SERVO_ANGLE,ALARM_STATUS
120,24,AUTO,30,2
```

> `server.py` also transparently supports legacy 2-column sketches (`ANGLE,DISTANCE_CM`) and JSON lines (`{"angle":120,"distance":24,...}`).

### 2. Serial Commands (`PC → Arduino`, `\n`-terminated)

| Command | Description |
| :--- | :--- |
| `MODE:AUTO` / `MODE:MANUAL` | Switch autonomous sweep vs. joystick/manual control |
| `FIRE` | Lock servo to `150°`, trigger critical state (`3`) & play laser buzzer sequence |
| `SCAN_SPEED:SLOW` / `NORMAL` / `FAST` | Adjust stepper increments & RPM (`8`, `16`, or `28` steps/cycle) |
| `PAN:LEFT` / `PAN:RIGHT` | Rotate turret `±24` steps in manual mode |
| `ALARM_DIST:<5..80>` | Dynamically update on-board critical alarm distance threshold (cm) |

### 3. WebSocket & REST API (`server.py`)

* **`GET /`** — Serves the `index.html` command interface.
* **`GET /api/status`** — Returns current telemetry snapshot, serial connection status, and detected COM ports.
* **`WS /ws`** — Bidirectional JSON stream:
  * **Server → Client:** `{"type": "TELEMETRY", ...}` and `{"type": "ACK", "command": "...", "dispatched": true}`
  * **Client → Server:**
    * `{"type": "COMMAND", "command": "FIRE"}`
    * `{"type": "SET_SIMULATION", "enabled": true}`
    * `{"type": "SET_ALARM_DIST", "value": 25}`
    * `{"type": "SET_PORT", "port": "COM7"}`

---

## 📂 Project Structure

```text
tactical-defense-hud/
├── arduino_radar/
│   └── arduino_radar.ino      # Arduino UNO firmware (HC-SR04, Stepper, Servo, Joystick, Buzzer)
├── assets/
│   ├── hud-radar.png          # Live AEGIS-7 HUD — Emerald sector scan
│   ├── hud-engagement.png     # Live AEGIS-7 HUD — DEFCON critical target lock & salvo
│   ├── live-setup.jpg         # Full hardware + laptop command center photo
│   └── hardware-circuit.jpg   # Close-up of Arduino UNO & breadboard wiring
├── index.html                 # Single-file Canvas HUD + Procedural Web Audio synthesizer
├── server.py                  # FastAPI + PySerial + WebSocket bridge & simulation engine
├── requirements.txt           # Python dependencies (fastapi, uvicorn, pyserial, websockets)
├── LICENSE                    # MIT License
└── README.md                  # Documentation (EN / TR)
```

---

## 🇹🇷 Türkçe Özet

**AEGIS-7 Taktiksel Savunma & Radar Komuta Merkezi**, Arduino UNO tabanlı ultrasonik radar kulesini gerçek zamanlı bir askeri komuta arayüzüne dönüştüren tam kapsamlı bir donanım + yazılım projesidir.

### Öne Çıkan Özellikler
* **Çift Modlu Donanım Kontrolü (`OTOMATİK` / `MANUEL`):** 28BYJ-48 step motor ile `0°–180°` sektör taraması yapar, HC-SR04 ile mesafe ölçer ve kritik mesafede (`< 20 cm`) kuleyi durdurup SG90 servoyu (`150°`) hedefe kilitler. Fiziksel buton (`Pin 2`), KY-023 joystick (`A0`, `A1`, `Pin 7`) veya web arayüzü üzerinden anlık kontrol sağlar.
* **Askeri Sınıf Web HUD (`index.html`):** Ek kütüphane gerektirmeyen HTML5 Canvas fosforlu radar ekranı, son 15 saniyelik mesafe osiloskobu, üst/yan kule şeması, hedef takip listesi (`TGT-01...`) ve otonom füze angajman animasyonları içerir.
* **Prosedürel Web Audio Ses Motoru:** Harici ses dosyası kullanmadan sonar pingi, 3 kademeli siren, klakson, Doppler efektli füze fırlatma ve patlama seslerini tarayıcıda gerçek zamanlı sentezler.
* **Donanımsız Simülasyon Modu:** Arduino bağlı olmasa bile arayüzdeki **Simülasyon Modu** (`S` tuşu) ile sahte hedefler üreterek tüm sistemi test edebilirsiniz.

### Hızlı Kurulum
```powershell
pip install -r requirements.txt
$env:RADAR_PORT="COM7"   # Arduino'nun bağlı olduğu seri port
python server.py
```
Tarayıcıdan **`http://localhost:8000`** adresini açın ve **`Enter`** tuşuyla komuta merkezine giriş yapın.

---

<div align="center">

Developed by **[Mehmet Mustafa Kınalı](https://github.com/mehmetmustafakinali)** • Released under the [MIT License](LICENSE)

</div>
