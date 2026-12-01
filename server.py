import asyncio
import json
import math
import os
import random
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Set

import serial
import serial.tools.list_ports
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse

# ============================================================================
# OTONOM SAVUNMA & RADAR KOMUTA MERKEZİ - PYTHON WEBSOCKET SUNUCUSU
# ============================================================================

SERIAL_PORT = os.getenv("RADAR_PORT", "COM7")
BAUD_RATE = int(os.getenv("RADAR_BAUD", "9600"))
BASE_DIR = Path(__file__).resolve().parent


class TacticalRadarController:
    def __init__(self, port: str = SERIAL_PORT, baud: int = BAUD_RATE):
        self.port = port
        self.baud = baud
        self.ser: serial.Serial | None = None
        self.connected = False
        self.simulation_mode = False
        self.last_error = ""

        # Anlık Telemetri Durumu
        self.angle = 90
        self.distance = 100
        self.mode = "AUTO"
        self.servo_angle = 30
        self.alarm_status = 0        # 0: SAFE, 1: WARN (35-50), 2: DANGER (alarm_dist-35), 3: CRITICAL (<alarm_dist)
        self.alarm_distance = 20     # Kritik tehdit eşiği (cm)
        self.warning_distance = 35   # Turuncu uyarı eşiği (cm)
        self.detect_distance = 50    # Sarı tespit eşiği (cm)
        self.scan_speed = "NORMAL"   # SLOW, NORMAL, FAST

        # Simülasyon Değişkenleri
        self._sim_angle = 0.0
        self._sim_dir = 1.0
        self._sim_fire_until = 0.0
        self._sim_targets = [
            {"angle": 42, "distance": 44, "drift": 0.15, "radial": -0.18, "hp": 2, "dead_until": 0.0},
            {"angle": 115, "distance": 27, "drift": -0.1, "radial": -0.22, "hp": 2, "dead_until": 0.0},
            {"angle": 148, "distance": 15, "drift": 0.05, "radial": 0.12, "hp": 2, "dead_until": 0.0},
        ]
        self._pending_hits: list[float] = []

        self.clients: Set[WebSocket] = set()
        self._running = True

    def list_available_ports(self) -> list[str]:
        try:
            return [p.device for p in serial.tools.list_ports.comports()]
        except Exception:
            return []

    def classify_alarm(self, distance: int, force_fire: bool = False) -> int:
        if force_fire:
            return 3
        if 0 < distance < self.alarm_distance:
            return 3  # KRİTİK TEHDİT - HEDEF KİLİTLENDİ
        if self.alarm_distance <= distance <= self.warning_distance:
            return 2  # DÜŞMAN UNSUR YAKLAŞIYOR
        if self.warning_distance < distance <= self.detect_distance:
            return 1  # BİLİNMEYEN CİSİM TESPİT EDİLDİ
        return 0      # TEMİZ SEKTÖR

    def try_connect_serial(self) -> bool:
        if self.simulation_mode:
            return False
        if self.ser and self.ser.is_open:
            self.connected = True
            return True
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=0.05)
            self.connected = True
            self.last_error = ""
            return True
        except Exception as exc:
            self.connected = False
            self.ser = None
            self.last_error = str(exc)
            return False

    def close_serial(self):
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
        self.ser = None
        self.connected = False

    def send_serial_command(self, cmd: str) -> bool:
        """Arduino'ya seri port üzerinden komut gönderir ve simülasyon durumunu günceller."""
        cmd = cmd.strip()
        if not cmd:
            return False

        # Yerel durumu da senkronize et (Hem simülasyon hem eski 2 sütunlu kod uyumu için)
        if cmd == "MODE:AUTO":
            self.mode = "AUTO"
        elif cmd == "MODE:MANUAL":
            self.mode = "MANUAL"
        elif cmd == "FIRE":
            self._sim_fire_until = time.time() + 1.3
            if self.simulation_mode:
                self._pending_hits.append(time.time() + 0.5)  # füze uçuş süresi
            self.servo_angle = 150
            self.alarm_status = 3
        elif cmd == "SCAN_SPEED:SLOW":
            self.scan_speed = "SLOW"
        elif cmd == "SCAN_SPEED:FAST":
            self.scan_speed = "FAST"
        elif cmd == "SCAN_SPEED:NORMAL":
            self.scan_speed = "NORMAL"
        elif cmd == "PAN:LEFT":
            self.mode = "MANUAL"
            self._sim_angle = max(0.0, self._sim_angle - 6.0)
            self.angle = int(round(self._sim_angle))
        elif cmd == "PAN:RIGHT":
            self.mode = "MANUAL"
            self._sim_angle = min(180.0, self._sim_angle + 6.0)
            self.angle = int(round(self._sim_angle))
        elif cmd.startswith("ALARM_DIST:"):
            try:
                val = int(cmd.split(":", 1)[1])
                self.alarm_distance = max(5, min(80, val))
                self.warning_distance = max(self.alarm_distance + 10, 35)
                self.detect_distance = max(self.warning_distance + 15, 50)
            except ValueError:
                pass

        if self.ser and self.ser.is_open and not self.simulation_mode:
            try:
                self.ser.write(f"{cmd}\n".encode("utf-8"))
                self.ser.flush()
                return True
            except Exception as exc:
                self.last_error = str(exc)
                self.close_serial()
                return False
        return self.simulation_mode

    def parse_serial_line(self, line: str) -> bool:
        """
        Hem yeni 5 parametreli formatı (`ACI,MESAFE,MOD,SERVO_ACI,ALARM_DURUMU`),
        hem mevcut 2 parametreli formatı (`ACI,MESAFE`), hem de JSON formatını destekler.
        """
        raw = line.strip()
        if not raw:
            return False

        if raw.startswith("{") and raw.endswith("}"):
            try:
                data = json.loads(raw)
                self.angle = max(0, min(180, int(data.get("angle", self.angle))))
                self.distance = max(1, min(250, int(data.get("distance", self.distance))))
                self.mode = str(data.get("mode", self.mode)).upper()
                self.servo_angle = int(data.get("servo_angle", self.servo_angle))
                self.alarm_status = int(
                    data.get("alarm_status", self.classify_alarm(self.distance))
                )
                return True
            except Exception:
                return False

        parts = [p.strip() for p in raw.split(",")]
        try:
            if len(parts) >= 5:
                self.angle = max(0, min(180, int(float(parts[0]))))
                self.distance = max(1, min(250, int(float(parts[1]))))
                self.mode = parts[2].upper() if parts[2] else "AUTO"
                self.servo_angle = max(0, min(180, int(float(parts[3]))))
                # Arduino'dan gelen alarm durumu veya sunucu eşiğine göre sınıflandırma
                raw_alarm = parts[4].upper()
                if raw_alarm.isdigit():
                    hw_alarm = int(raw_alarm)
                elif raw_alarm in ("CRITICAL", "LOCKED", "ALARM", "1", "TRUE"):
                    hw_alarm = 3
                else:
                    hw_alarm = 0
                computed_alarm = self.classify_alarm(
                    self.distance, force_fire=(time.time() < self._sim_fire_until)
                )
                self.alarm_status = max(hw_alarm, computed_alarm)
                self._sim_angle = float(self.angle)
                return True
            elif len(parts) >= 2:
                # Mevcut sketch_oct29a.ino (ACI,MESAFE) ile %100 geriye dönük uyumluluk
                self.angle = max(0, min(180, int(float(parts[0]))))
                self.distance = max(1, min(250, int(float(parts[1]))))
                force_fire = time.time() < self._sim_fire_until
                self.alarm_status = self.classify_alarm(self.distance, force_fire=force_fire)
                self.servo_angle = 150 if self.alarm_status == 3 else 30
                self._sim_angle = float(self.angle)
                return True
        except ValueError:
            return False
        return False

    def step_simulation(self):
        """Arduino bağlı değilken veya Simülasyon Modu açıkken gerçekçi radar verisi üretir."""
        now = time.time()
        force_fire = now < self._sim_fire_until

        # Hız katsayısı
        speed_step = 2.6
        if self.scan_speed == "SLOW":
            speed_step = 1.2
        elif self.scan_speed == "FAST":
            speed_step = 4.6

        # Otomatik modda kule taraması (Kritik kilitlenmede hedefte sabit kalır)
        if self.mode == "AUTO":
            if self.alarm_status != 3 or not force_fire:
                # Eğer 20 cm altı kritik hedef varsa kısa süre kilitli kal, sonra devam et
                if self.alarm_status == 3 and random.random() < 0.72:
                    pass
                else:
                    self._sim_angle += speed_step * self._sim_dir
                    if self._sim_angle >= 180.0:
                        self._sim_angle = 180.0
                        self._sim_dir = -1.0
                    elif self._sim_angle <= 0.0:
                        self._sim_angle = 0.0
                        self._sim_dir = 1.0

        # Ateş altında kule hedefi takip eder
        if force_fire:
            alive = [
                x for x in self._sim_targets
                if now >= x["dead_until"] and abs(x["angle"] - self._sim_angle) <= 25
            ]
            if alive:
                tgt = min(alive, key=lambda x: abs(x["angle"] - self._sim_angle))
                self._sim_angle = float(tgt["angle"])

        # Füze isabetleri (fırlatmadan ~0.5 sn sonra)
        due = [h for h in self._pending_hits if h <= now]
        if due:
            self._pending_hits = [h for h in self._pending_hits if h > now]
            for _ in due:
                cands = [
                    x for x in self._sim_targets
                    if now >= x["dead_until"]
                    and abs(x["angle"] - self._sim_angle) <= 22
                    and x["distance"] <= 55
                ]
                if cands:
                    tgt = min(cands, key=lambda x: abs(x["angle"] - self._sim_angle))
                    tgt["hp"] -= 1
                    if tgt["hp"] <= 0:
                        tgt["dead_until"] = now + 8.0

        self.angle = int(round(self._sim_angle))

        # Simüle edilen hedefleri hareket ettir
        detected_dist = 95
        for t in self._sim_targets:
            if now < t["dead_until"]:
                continue
            if t["dead_until"]:
                t["dead_until"] = 0.0
                t["hp"] = 2
                t["distance"] = 48.0
                t["radial"] = -abs(t["radial"])
            t["angle"] += t["drift"]
            if t["angle"] < 12 or t["angle"] > 168:
                t["drift"] = -t["drift"]

            t["distance"] += t["radial"]
            if t["distance"] < 11:
                t["distance"] = 11
                t["radial"] = abs(t["radial"])
            elif t["distance"] > 49:
                t["distance"] = 49
                t["radial"] = -abs(t["radial"])

            # Tarama açısı hedefe yakınsa sensör okuması üret
            if abs(self.angle - t["angle"]) <= 5.5:
                jitter = random.uniform(-0.8, 0.8)
                cand = int(round(t["distance"] + jitter))
                detected_dist = min(detected_dist, max(6, cand))

        self.distance = detected_dist
        self.alarm_status = self.classify_alarm(self.distance, force_fire=force_fire)
        self.servo_angle = 150 if self.alarm_status == 3 else 30

    def build_payload(self) -> dict:
        return {
            "type": "TELEMETRY",
            "angle": self.angle,
            "distance": self.distance,
            "mode": self.mode,
            "servo_angle": self.servo_angle,
            "alarm_status": self.alarm_status,
            "alarm_distance": self.alarm_distance,
            "scan_speed": self.scan_speed,
            "connected": self.connected,
            "simulation": self.simulation_mode,
            "port": self.port,
            "baud": self.baud,
            "available_ports": self.list_available_ports(),
            "timestamp": time.strftime("%H:%M:%S"),
        }

    async def broadcast(self, message: dict):
        if not self.clients:
            return
        dead: list[WebSocket] = []
        payload = json.dumps(message)
        for ws in list(self.clients):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)

    async def telemetry_loop(self):
        last_reconnect_attempt = 0.0
        while self._running:
            updated = False

            if self.simulation_mode:
                self.step_simulation()
                updated = True
                await asyncio.sleep(0.055)
            else:
                now = time.time()
                if not self.connected and (now - last_reconnect_attempt > 2.0):
                    last_reconnect_attempt = now
                    self.try_connect_serial()

                if self.connected and self.ser:
                    try:
                        lines_read = 0
                        while self.ser.in_waiting > 0 and lines_read < 10:
                            raw_line = self.ser.readline().decode("utf-8", errors="ignore")
                            if self.parse_serial_line(raw_line):
                                updated = True
                            lines_read += 1
                    except Exception as exc:
                        self.last_error = str(exc)
                        self.close_serial()

                await asyncio.sleep(0.035)

            if updated or int(time.time() * 10) % 5 == 0:
                await self.broadcast(self.build_payload())


controller = TacticalRadarController()


@asynccontextmanager
async def lifespan(app: FastAPI):
    controller.try_connect_serial()
    task = asyncio.create_task(controller.telemetry_loop())
    yield
    controller._running = False
    task.cancel()
    controller.close_serial()


app = FastAPI(title="Tactical Defense & Radar HUD Server", lifespan=lifespan)


@app.get("/")
async def serve_hud():
    return FileResponse(BASE_DIR / "index.html")


@app.get("/api/status")
async def get_status():
    return JSONResponse(controller.build_payload())


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    controller.clients.add(websocket)
    await websocket.send_text(json.dumps(controller.build_payload()))

    try:
        while True:
            raw_msg = await websocket.receive_text()
            try:
                msg = json.loads(raw_msg)
            except json.JSONDecodeError:
                msg = {"type": "COMMAND", "command": raw_msg}

            msg_type = msg.get("type", "COMMAND")

            if msg_type == "COMMAND":
                cmd = str(msg.get("command", "")).strip()
                ok = controller.send_serial_command(cmd)
                await controller.broadcast(
                    {
                        "type": "ACK",
                        "command": cmd,
                        "dispatched": ok,
                        "timestamp": time.strftime("%H:%M:%S"),
                    }
                )
                await controller.broadcast(controller.build_payload())

            elif msg_type == "SET_SIMULATION":
                enabled = bool(msg.get("enabled", False))
                controller.simulation_mode = enabled
                if enabled:
                    controller.close_serial()
                else:
                    controller.try_connect_serial()
                await controller.broadcast(controller.build_payload())

            elif msg_type == "SET_ALARM_DIST":
                val = int(msg.get("value", 20))
                controller.send_serial_command(f"ALARM_DIST:{val}")
                await controller.broadcast(controller.build_payload())

            elif msg_type == "SET_PORT":
                new_port = str(msg.get("port", SERIAL_PORT)).strip()
                if new_port:
                    controller.close_serial()
                    controller.port = new_port
                    controller.try_connect_serial()
                    await controller.broadcast(controller.build_payload())

    except WebSocketDisconnect:
        controller.clients.discard(websocket)
    except Exception:
        controller.clients.discard(websocket)


if __name__ == "__main__":
    print("=" * 68)
    print(" [TACTICAL DEFENSE HUD] KOMUTA MERKEZI SUNUCUSU BASLATILIYOR...")
    print(f" -> Hedef Seri Port : {SERIAL_PORT} @ {BAUD_RATE} Baud")
    print(" -> Komuta Arayuzu  : http://localhost:8000")
    print("=" * 68)
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
