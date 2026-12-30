#!/usr/bin/env python3
"""A fake H-Buddy to try the page without the board.

Usage: fake_server.py [port] [scene]     password: test1234     defaults: 8088 home
Scenes: home new no_microphones broken_microphone two_microphones behind voice_lite overload default_name unpaired disconnected no_network muted error listening thinking speaking rolled_back music music_listening bluetooth bluetooth_empty no_address
Changes on the fly: GET /fake?scene=muted   GET /fake?action=expire|vanish|return|pair|mute|broken
"""
import base64
import copy
import hashlib
import json
import math
import random
import re
import socket
import struct
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import build

PASSWORD = "test1234"
SECRETS = {("network", "password"), ("mqtt", "password"), ("access", "password")}
CONF = {
    "general": {"name": "Kitchen"},
    "network": {"ssid": "Smith Home", "password": {"set": True}, "hostname": "h-buddy-3f8c", "static_ip": False, "ip": "", "netmask": "255.255.255.0", "gateway": "", "dns": ""},
    "assistant": {"address": "https://home.example.org"},
    "mqtt": {"enabled": False, "address": "", "port": 1883, "user": "", "password": {"set": False}, "prefix": "homeassistant"},
    "audio": {"volume": 45, "max_volume": 100, "music_during_dialogue": 10, "music_output": "speakers", "interruptible": True, "mics_used": 4, "mic_clock_reduced": False, "gain_db": 18, "sounds": True},
    "wake_word": {"enabled": True, "sensitivity": 60, "model": "okay_nabu", "models": [{"id": "okay_nabu", "name": "Okay Nabu"}, {"id": "hey_jarvis", "name": "Hey Jarvis"}]},
    "light": {"enabled": True, "brightness": 60, "night": True, "night_from": "22:30", "night_to": "07:00", "night_brightness": 10},
    "button": {"short": "talk", "factory_reset": True},
    "access": {"password": {"set": True}, "session_min": 60},
}
CROSS = [[-35, 0], [35, 0], [0, -35], [0, 35]]  # like geometry::MICROPHONES_MM of the S31
STATUS = {
    "model": "H-Buddy S31", "version": "1.0.0", "state": "idle", "error": None, "setup": False,
    "network": {"connected": True, "ssid": "Smith Home", "ip": "192.168.1.60", "rssi": -58, "mac": "A0:B1:C2:D3:3F:8C", "hostname": "h-buddy-3f8c", "error": None},
    "assistant": {"connected": True, "paired": True, "latency_ms": 38, "error": None}, "mqtt": {"enabled": False, "connected": False, "error": None},
    "audio": {"volume": 45, "muted": False, "microphones": [True] * 4, "realtime": 0, "used": [True] * 4, "positions": CROSS}, "memory": {"free": 92160, "minimum": 61440, "block": 45056},
    "temperature_c": 51.5, "cpu": [34, 12], "restart": {"reason": "power_on", "count": 3}, "update": {"on_trial": False, "rolled_back": False, "models": True},
    "music": {"state": "stopped", "title": "", "artist": "", "output": "speakers", "ducked": False}, "bluetooth": {"available": False, "connected": False, "name": None, "error": None, "latency_ms": None},
}
TRACK = {"state": "playing", "title": "Clair de lune", "artist": "Claude Debussy"}
EXTERNAL = [{"id": "a1", "name": "Living room speaker", "rssi": -55}, {"id": "b2", "name": "Bedroom TV", "rssi": -79}]
SCENES = {
    "home": {}, "new": {"state": "setup", "setup": True, "network": {"connected": False, "ssid": "", "ip": ""}, "assistant": {"paired": False, "connected": False}},
    "no_microphones": {"audio": {"microphones": [False] * 4}}, "broken_microphone": {"state": "listening", "audio": {"microphones": [True, True, True, False]}},
    "two_microphones": {"state": "listening", "audio": {"microphones": [True] * 2, "used": [True] * 2, "positions": None}}, "behind": {"state": "listening"}, "overload": {"audio": {"realtime": 2}}, "default_name": {}, "voice_lite": {"audio": {"microphones": [], "used": [], "positions": []}},
    "unpaired": {"assistant": {"paired": False, "connected": False}}, "disconnected": {"assistant": {"connected": False}},
    "no_address": {"assistant": {"paired": False, "connected": False, "error": "The Home Assistant address is missing."}},
    "no_network": {"state": "offline", "network": {"connected": False, "error": "password"}, "assistant": {"connected": False}},
    "muted": {"state": "muted", "audio": {"muted": True, "microphones": [False] * 4}}, "error": {"state": "error", "error": "The speakers are not responding.", "restart": {"reason": "brownout"}, "memory": {"free": 20000}},
    "listening": {"state": "listening"}, "thinking": {"state": "thinking"}, "speaking": {"state": "speaking"}, "music": {"music": TRACK}, "bluetooth": {"music": {**TRACK, "output": "bluetooth"}, "bluetooth": {"available": True, "connected": True, "name": "Living room speaker", "latency_ms": 230}},
    "bluetooth_empty": {"bluetooth": {"available": True}}, "music_listening": {"state": "listening", "music": TRACK}, "rolled_back": {"update": {"rolled_back": True}},
}
NETWORKS = [("Smith Home", -52, True), ("Smith Home", -71, True), ("Jones Home", -67, True), ("Guests", -73, False), ("Flat 3", -84, True)]


class Board:
    def __init__(self, scene):
        self.sessions, self.failures, self.live, self.lock = {}, 0, set(), threading.Lock()
        self.scene(scene)

    def scene(self, name):
        self.conf, self.status, self.started, self.gone = copy.deepcopy(CONF), copy.deepcopy(STATUS), time.time() - 7384, 0
        for k, v in SCENES[name].items():
            self.status[k].update(v) if isinstance(v, dict) else self.status.update({k: v})
        self.broken = False
        self.voice_from = 178 if name == "behind" else -52
        if name == "two_microphones":  # like the HW-394: no echo cancellation
            del self.conf["audio"]["interruptible"], self.conf["audio"]["mics_used"], self.conf["audio"]["mic_clock_reduced"], self.status["audio"]["positions"]
            self.status["update"]["models"] = False
        if name == "default_name":
            self.conf["general"]["name"] = "H-Buddy"
        if name in ("new", "no_address"):
            self.conf["assistant"]["address"] = ""
        if name == "new":
            self.conf["general"]["name"], self.conf["network"]["ssid"] = "H-Buddy", ""

    def restart(self, seconds=6, reason="requested"):
        self.sessions.clear()
        self.gone, self.started = time.time() + seconds, time.time() + seconds
        self.status["restart"] = {"reason": reason, "count": self.status["restart"]["count"] + 1}

    def snapshot(self, csrf):
        s = copy.deepcopy(self.status)
        s["music"]["ducked"] = s["music"]["state"] == "playing" and s["state"] in ("listening", "thinking", "speaking")
        return {**s, "name": self.conf["general"]["name"], "csrf": csrf, "uptime_s": int(time.time() - self.started), "time": int(time.time())}

    def send(self, m):
        text = json.dumps(m, ensure_ascii=False).encode()
        head = bytes([0x81, len(text)]) if len(text) < 126 else b"\x81\x7e" + struct.pack(">H", len(text))
        for s in list(self.live):
            try:
                s.sendall(head + text)
            except OSError:
                self.live.discard(s)

    def dialogue(self, text):
        self.send({"type": "question_text", "text": text})
        self.status["state"] = "thinking"
        time.sleep(1.5)
        if self.status["state"] != "thinking":
            return
        if "error" in text:
            self.send({"type": "error", "code": "service", "message": "The assistant can’t answer right now. Try again shortly."})
        else:
            self.status["state"] = "speaking"
            self.send({"type": "answer_text", "text": "Yesterday the house used 11.4 kWh. Solar covered 6.2 of them, a little over half."})
            time.sleep(2.5)
        self.status["state"] = "idle"

    def metrics(self):
        t, st = time.time(), self.status["state"]
        voice = st == "listening"
        base = -28 + 9 * math.sin(t * 5) if voice else -66 + random.random() * 4
        mic = self.status["audio"]["microphones"]
        self.send({"type": "metrics", "state": st, "microphones": mic, "levels": [round(base - 3 * i, 1) if m else -90 for i, m in enumerate(mic)],
                   "direction": round(math.remainder(self.voice_from + 8 * math.sin(t * 2), 360), 1) if voice and all(mic) else None, "muted": self.status["audio"]["muted"], "confidence": round(.5 + .4 * math.sin(t), 2) if voice else 0.05})


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    board: Board

    def log_message(self, *_):
        pass

    def reply(self, code, body=None, content_type="application/json", **headers):
        data = body if isinstance(body, bytes) else json.dumps({} if body is None else body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in {"Content-Type": content_type, "Content-Length": len(data), "Cache-Control": "no-store", **headers}.items():
            self.send_header(k.replace("_", "-"), str(v))
        self.end_headers()
        self.wfile.write(data)

    def handle_request(self):
        s, url = self.board, urlparse(self.path)
        if url.path == "/fake":
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            if "scene" in q:
                s.scene(q["scene"])
            match q.get("action"):
                case "expire": s.sessions.clear()
                case "vanish": s.gone = time.time() + 3600
                case "return": s.gone = 0
                case "mute": s.status["audio"]["muted"], s.status["state"] = True, "muted"  # like the button held for 3 seconds
                case "broken": s.broken = True
                case "pair": s.status["assistant"].update(paired=True, connected=True)
            return self.reply(200)
        if time.time() < s.gone:
            self.close_connection = True
            return self.connection.close()
        if not url.path.startswith("/api/"):
            gz, _, info = build.build()
            return self.reply(200, gz, "text/html; charset=utf-8", Content_Encoding="gzip", Content_Security_Policy=info["csp"], ETag=info["etag"], X_Content_Type_Options="nosniff")
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if self.command != "GET" else b""
        what, fresh = f"{self.command} {url.path[5:]}", s.status["setup"]
        if what == "POST login":
            return self.login(json.loads(body))
        m = re.search(r"sid=(\w+)", self.headers.get("Cookie") or "")
        csrf = s.sessions.get(m[1]) if m else None
        if not csrf and not fresh:
            return self.reply(401, {"error": "session", "name": s.conf["general"]["name"]})
        csrf = csrf or "new"
        if self.command != "GET" and self.headers.get("X-CSRF") != csrf:
            return self.reply(403, {"error": "csrf", "message": "Reload the page."})
        if what == "GET live":
            return self.live()
        self.api(what, body, csrf)

    do_GET = do_POST = do_PATCH = do_DELETE = handle_request

    def open_session(self):
        sid, csrf = f"{random.getrandbits(64):x}", f"{random.getrandbits(64):x}"
        self.board.sessions[sid] = csrf
        return csrf, {"Set_Cookie": f"sid={sid}; HttpOnly; SameSite=Strict; Path=/"}

    def login(self, c):
        s = self.board
        if c.get("password") == PASSWORD:
            s.failures = 0
            csrf, headers = self.open_session()
            return self.reply(200, {"csrf": csrf}, **headers)
        s.failures += 1
        if s.failures >= 5:
            s.failures = 0
            return self.reply(429, {"error": "wait", "wait_s": 5})
        self.reply(401, {"error": "password", "attempts_left": 5 - s.failures})

    def api(self, what, body, csrf):
        s = self.board
        c = json.loads(body) if body[:1] == b"{" else {}
        match what:
            case "GET status": self.reply(200, s.snapshot(csrf))
            case "GET config": self.reply(200, s.conf)
            case "PATCH config": self.configure(c)
            case "GET networks":
                time.sleep(.4)
                self.reply(200, {"in_progress": False, "networks": [dict(zip(("ssid", "rssi", "secured"), r)) for r in NETWORKS]})
            case "POST assistant/pair":
                if not s.conf["assistant"]["address"]:
                    return self.reply(409, {"error": "assistant", "message": "Enter the Home Assistant address first."})
                self.reply(200, {"code": "482615", "expires_s": 300})
            case "DELETE assistant/pair":
                s.status["assistant"].update(paired=False, connected=False)
                self.reply(200)
            case "GET bluetooth": self.reply(200, {"in_progress": False, "devices": EXTERNAL})
            case "POST bluetooth":
                s.status["bluetooth"].update(connected=c["id"] == "a1", name="Living room speaker" if c["id"] == "a1" else None, error=None if c["id"] == "a1" else "The other speaker refused.")
                self.reply(202)
            case "DELETE bluetooth":
                s.status["bluetooth"].update(connected=False, name=None)
                self.reply(200)
            case "POST ask":
                threading.Thread(target=s.dialogue, args=(c["text"],), daemon=True).start()
                self.reply(202)
            case "POST command": self.command_action(c)
            case "POST update":
                if len(body) < 1000:
                    return self.reply(400, {"error": "file", "message": "The file is damaged or incomplete. Download it again."})
                s.status["version"] = "1.1.0"
                s.status["update"] = {"on_trial": True, "rolled_back": False, "models": True}
                self.reply(200)
                s.restart(reason="update")
            case "POST update/models":
                if len(body) < 40:
                    return self.reply(400, {"error": "update", "message": "The models file has the wrong size."})
                self.reply(200)
                s.restart(reason="update")
            case "GET log":
                lines = [(.3, "I", "system", "Start, version 1.0.0"), (2.1, "I", "network", "Connected, signal -58"), (2.9, "W", "clock", "Time not received yet, trying again"),
                         (4.2, "I", "assistant", "Ready"), (91.7, "E", "voice", "Microphone 4 is not responding"), (93.0, "I", "voice", "Using the other three")]
                self.reply(200, {"lines": [dict(zip(("s", "level", "module", "text"), r)) for r in lines]})
            case "GET diagnostics": self.reply(200, s.snapshot(""), Content_Disposition='attachment; filename="h-buddy-diagnostics.json"')
            case "POST logout":
                s.sessions.clear()
                self.reply(200)
            case _: self.reply(404, {"error": "not_found", "message": "This function does not exist."})

    def command_action(self, c):
        s = self.board
        match c.get("action"):
            case "button":
                audio, now = s.status["audio"], s.status["state"]
                result = "muted" if audio["muted"] else "no_microphones" if not any(audio["microphones"]) else {"idle": "listening", "listening": "cancelled", "thinking": "stopped", "speaking": "stopped"}.get(now, "busy")
                s.status["state"] = {"listening": "listening", "cancelled": "idle", "stopped": "idle"}.get(result, now)
                return self.reply(200, {"result": result})
            case "mute":
                if s.broken:
                    return self.reply(503, {"error": "mute", "message": "I couldn’t mute the microphones."})
                s.status["audio"]["muted"] = c["enabled"]
                s.status["state"] = "muted" if c["enabled"] else "idle"
                return self.reply(200, {"muted": c["enabled"]})
            case "volume": s.status["audio"]["volume"] = s.conf["audio"]["volume"] = c["value"]
            case "music_pause" | "music_resume" | "music_stop" as m: s.status["music"]["state"] = {"music_pause": "paused", "music_resume": "playing"}.get(m, "stopped")
            case "stop": s.status["state"] = "idle"
            case "factory_reset" if c.get("password") != PASSWORD:
                return self.reply(400, {"error": "password", "message": "Wrong password."})
        self.reply(200)
        if c.get("action") in ("restart", "factory_reset"):
            s.restart()

    def configure(self, c):
        s, errors = self.board, {}
        address = c.get("assistant", {}).get("address")
        if address and not re.fullmatch(r"https://[A-Za-z0-9][A-Za-z0-9.-]*(:\d+)?", address):
            errors["assistant.address"] = "Enter an address like https://home.example.org, with nothing after it."
        if c.get("mqtt", {}).get("address") == "wrong":
            errors["mqtt.address"] = "This address is not written correctly."
        if c.get("access", {}).get("current_password", PASSWORD) != PASSWORD:
            errors["access.current_password"] = "The current password is wrong."
        if errors:
            return self.reply(400, {"error": "fields", "errors": errors})
        for section, entries in c.items():
            for k, v in entries.items():
                if k != "current_password":
                    s.conf[section][k] = {"set": bool(v)} if (section, k) in SECRETS else v
        count = s.conf["audio"].get("mics_used", 2)
        s.status["audio"]["used"] = [i < count for i in range(len(s.status["audio"]["microphones"]))]
        s.status["mqtt"]["enabled"] = s.conf["mqtt"]["enabled"]
        headers, r = {}, {"restart_required": "hostname" in c.get("network", {}), "errors": {}}
        if s.status["setup"]:
            r["csrf"], headers = self.open_session()
            s.status.update(setup=False, state="offline")
            s.status["network"]["error"] = None
            correct = c["network"]["password"] != "wrong-one"

            def outcome():
                time.sleep(2)
                if correct:
                    s.status["network"].update(connected=True, ssid=c["network"]["ssid"], ip="192.168.1.60", error=None)
                    s.status["state"] = "idle"
                else:
                    s.status["network"]["error"] = "password"
                    s.status.update(setup=True, state="setup")
            threading.Thread(target=outcome, daemon=True).start()
        self.reply(200, r, **headers)

    def live(self):
        key = base64.b64encode(hashlib.sha1((self.headers["Sec-WebSocket-Key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        self.connection.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {key}\r\n\r\n".encode())
        self.board.live.add(self.connection)
        try:
            while time.time() >= self.board.gone and (d := self.connection.recv(512)) and d[0] & 15 != 8:
                pass
        except OSError:
            pass
        self.board.live.discard(self.connection)
        try:
            self.connection.sendall(b"\x88\x00")
        except OSError:
            pass
        self.close_connection = True


def main():
    port, scene = int(sys.argv[1]) if len(sys.argv) > 1 else 8088, sys.argv[2] if len(sys.argv) > 2 else "home"
    Handler.board = Board(scene)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.handle_error = lambda *_: None  # a browser closing half way is not an error

    def tick():
        while True:
            time.sleep(.1)
            if time.time() < Handler.board.gone:
                for s in list(Handler.board.live):
                    s.shutdown(socket.SHUT_RDWR)
                    Handler.board.live.discard(s)
            elif Handler.board.live:
                Handler.board.metrics()
    threading.Thread(target=tick, daemon=True).start()
    print(f"http://127.0.0.1:{port}  scene: {scene}  password: {PASSWORD}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
