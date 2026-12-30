#!/usr/bin/env python3
"""H-Buddy finto per provare la pagina senza la scheda.

Uso: server_finto.py [porta] [scena]     password: prova1234     predefiniti: 8088 casa
Scene: casa nuova senza_microfoni microfono_guasto due_microfoni dietro voce_ridotta affanno predefinito non_abbinato non_collegato senza_rete muto errore ascolto pensa parla annullato musica musica_ascolto bluetooth bluetooth_vuoto senza_indirizzo
Cambio al volo: GET /finto?scena=muto   GET /finto?azione=scadi|sparisci|torna|abbina|muto|rotto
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

import costruisci

PASSWORD = "prova1234"
SEGRETI = {("rete", "password"), ("mqtt", "password"), ("accesso", "password")}
CONF = {
    "generale": {"nome": "Cucina"},
    "rete": {"ssid": "Casa Rossi", "password": {"impostata": True}, "nome_host": "h-buddy-3f8c", "ip_fisso": False, "ip": "", "maschera": "255.255.255.0", "gateway": "", "dns": ""},
    "assistente": {"indirizzo": "https://casa.example.org"},
    "mqtt": {"attivo": False, "indirizzo": "", "porta": 1883, "utente": "", "password": {"impostata": False}, "prefisso": "homeassistant"},
    "audio": {"volume": 45, "volume_massimo": 100, "musica_durante_dialogo": 10, "uscita_musica": "casse", "interrompibile": True, "microfoni_usati": 4, "clock_microfoni_ridotto": False, "guadagno_db": 18, "suoni": True},
    "parola": {"attiva": True, "sensibilita": 60, "modello": "okay_nabu", "modelli": [{"id": "okay_nabu", "nome": "Okay Nabu"}, {"id": "hey_jarvis", "nome": "Hey Jarvis"}]},
    "luce": {"attiva": True, "luminosita": 60, "notte": True, "notte_da": "22:30", "notte_a": "07:00", "notte_luminosita": 10},
    "tasto": {"corto": "parla", "ripristino": True},
    "accesso": {"password": {"impostata": True}, "durata_min": 60},
}
CROCE = [[-35, 0], [35, 0], [0, -35], [0, 35]]  # come geometria::MICROFONI_MM della S31
STATO = {
    "modello": "H-Buddy S31", "versione": "1.0.0", "stato": "riposo", "errore": None, "configurazione": False,
    "rete": {"collegata": True, "ssid": "Casa Rossi", "ip": "192.168.1.60", "rssi": -58, "mac": "A0:B1:C2:D3:3F:8C", "nome_host": "h-buddy-3f8c", "errore": None},
    "assistente": {"collegato": True, "abbinato": True, "ritardo_ms": 38, "errore": None}, "mqtt": {"attivo": False, "collegato": False, "errore": None},
    "audio": {"volume": 45, "muto": False, "microfoni": [True] * 4, "tempo_reale": 0, "usati": [True] * 4, "posizioni": CROCE}, "memoria": {"libera": 92160, "minima": 61440, "blocco": 45056},
    "temperatura_c": 51.5, "cpu": [34, 12], "riavvio": {"motivo": "accensione", "numero": 3}, "aggiornamento": {"in_prova": False, "annullato": False, "modelli": True},
    "musica": {"stato": "ferma", "titolo": "", "artista": "", "uscita": "casse", "abbassata": False}, "bluetooth": {"disponibile": False, "collegato": False, "nome": None, "errore": None, "ritardo_ms": None},
}
BRANO = {"stato": "suona", "titolo": "Il cielo in una stanza", "artista": "Gino Paoli"}
ESTERNI = [{"id": "a1", "nome": "Cassa del salotto", "rssi": -55}, {"id": "b2", "nome": "TV camera", "rssi": -79}]
SCENE = {
    "casa": {}, "nuova": {"stato": "configurazione", "configurazione": True, "rete": {"collegata": False, "ssid": "", "ip": ""}, "assistente": {"abbinato": False, "collegato": False}},
    "senza_microfoni": {"audio": {"microfoni": [False] * 4}}, "microfono_guasto": {"stato": "ascolto", "audio": {"microfoni": [True, True, True, False]}},
    "due_microfoni": {"stato": "ascolto", "audio": {"microfoni": [True] * 2, "usati": [True] * 2, "posizioni": None}}, "dietro": {"stato": "ascolto"}, "affanno": {"audio": {"tempo_reale": 2}}, "predefinito": {}, "voce_ridotta": {"audio": {"microfoni": [], "usati": [], "posizioni": []}},
    "non_abbinato": {"assistente": {"abbinato": False, "collegato": False}}, "non_collegato": {"assistente": {"collegato": False}},
    "senza_indirizzo": {"assistente": {"abbinato": False, "collegato": False, "errore": "Manca l'indirizzo di Home Assistant."}},
    "senza_rete": {"stato": "senza_rete", "rete": {"collegata": False, "errore": "password"}, "assistente": {"collegato": False}},
    "muto": {"stato": "muto", "audio": {"muto": True, "microfoni": [False] * 4}}, "errore": {"stato": "errore", "errore": "Le casse non rispondono.", "riavvio": {"motivo": "tensione"}, "memoria": {"libera": 20000}},
    "ascolto": {"stato": "ascolto"}, "pensa": {"stato": "pensa"}, "parla": {"stato": "parla"}, "musica": {"musica": BRANO}, "bluetooth": {"musica": {**BRANO, "uscita": "bluetooth"}, "bluetooth": {"disponibile": True, "collegato": True, "nome": "Cassa del salotto", "ritardo_ms": 230}},
    "bluetooth_vuoto": {"bluetooth": {"disponibile": True}}, "musica_ascolto": {"stato": "ascolto", "musica": BRANO}, "annullato": {"aggiornamento": {"annullato": True}},
}
RETI = [("Casa Rossi", -52, True), ("Casa Rossi", -71, True), ("Casa Bianchi", -67, True), ("Ospiti", -73, False), ("Appartamento 3", -84, True)]


class Scheda:
    def __init__(self, scena):
        self.sessioni, self.sbagliate, self.vivi, self.lucchetto = {}, 0, set(), threading.Lock()
        self.scena(scena)

    def scena(self, nome):
        self.conf, self.stato, self.acceso, self.sparita = copy.deepcopy(CONF), copy.deepcopy(STATO), time.time() - 7384, 0
        for k, v in SCENE[nome].items():
            self.stato[k].update(v) if isinstance(v, dict) else self.stato.update({k: v})
        self.rotto = False
        self.voce_da = 178 if nome == "dietro" else -52
        if nome == "due_microfoni":  # come la HW-394: niente cancellazione dell'eco
            del self.conf["audio"]["interrompibile"], self.conf["audio"]["microfoni_usati"], self.conf["audio"]["clock_microfoni_ridotto"], self.stato["audio"]["posizioni"]
            self.stato["aggiornamento"]["modelli"] = False
        if nome == "predefinito":
            self.conf["generale"]["nome"] = "H-Buddy"
        if nome in ("nuova", "senza_indirizzo"):
            self.conf["assistente"]["indirizzo"] = ""
        if nome == "nuova":
            self.conf["generale"]["nome"], self.conf["rete"]["ssid"] = "H-Buddy", ""

    def riavvia(self, secondi=6, motivo="richiesta"):
        self.sessioni.clear()
        self.sparita, self.acceso = time.time() + secondi, time.time() + secondi
        self.stato["riavvio"] = {"motivo": motivo, "numero": self.stato["riavvio"]["numero"] + 1}

    def foto(self, csrf):
        s = copy.deepcopy(self.stato)
        s["musica"]["abbassata"] = s["musica"]["stato"] == "suona" and s["stato"] in ("ascolto", "pensa", "parla")
        return {**s, "nome": self.conf["generale"]["nome"], "csrf": csrf, "acceso_da_s": int(time.time() - self.acceso), "ora": int(time.time())}

    def manda(self, m):
        testo = json.dumps(m, ensure_ascii=False).encode()
        testa = bytes([0x81, len(testo)]) if len(testo) < 126 else b"\x81\x7e" + struct.pack(">H", len(testo))
        for s in list(self.vivi):
            try:
                s.sendall(testa + testo)
            except OSError:
                self.vivi.discard(s)

    def dialogo(self, testo):
        self.manda({"tipo": "testo_domanda", "testo": testo})
        self.stato["stato"] = "pensa"
        time.sleep(1.5)
        if self.stato["stato"] != "pensa":
            return
        if "errore" in testo:
            self.manda({"tipo": "errore", "codice": "servizio", "messaggio": "L’assistente non riesce a rispondere adesso. Riprova tra poco."})
        else:
            self.stato["stato"] = "parla"
            self.manda({"tipo": "testo_risposta", "testo": "Ieri la casa ha usato 11,4 kWh. Il fotovoltaico ne ha coperti 6,2, un po’ più della metà."})
            time.sleep(2.5)
        self.stato["stato"] = "riposo"

    def misura(self):
        t, st = time.time(), self.stato["stato"]
        voce = st == "ascolto"
        base = -28 + 9 * math.sin(t * 5) if voce else -66 + random.random() * 4
        mic = self.stato["audio"]["microfoni"]
        self.manda({"tipo": "misure", "stato": st, "microfoni": mic, "livelli": [round(base - 3 * i, 1) if m else -90 for i, m in enumerate(mic)],
                    "direzione": round(math.remainder(self.voce_da + 8 * math.sin(t * 2), 360), 1) if voce and all(mic) else None, "muto": self.stato["audio"]["muto"], "fiducia": round(.5 + .4 * math.sin(t), 2) if voce else 0.05})


class Porta(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    scheda: Scheda

    def log_message(self, *_):
        pass

    def rispondi(self, codice, corpo=None, tipo="application/json", **testate):
        dati = corpo if isinstance(corpo, bytes) else json.dumps({} if corpo is None else corpo, ensure_ascii=False).encode()
        self.send_response(codice)
        for k, v in {"Content-Type": tipo, "Content-Length": len(dati), "Cache-Control": "no-store", **testate}.items():
            self.send_header(k.replace("_", "-"), str(v))
        self.end_headers()
        self.wfile.write(dati)

    def gestisci(self):
        s, url = self.scheda, urlparse(self.path)
        if url.path == "/finto":
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            if "scena" in q:
                s.scena(q["scena"])
            match q.get("azione"):
                case "scadi": s.sessioni.clear()
                case "sparisci": s.sparita = time.time() + 3600
                case "torna": s.sparita = 0
                case "muto": s.stato["audio"]["muto"], s.stato["stato"] = True, "muto"  # come il tasto tenuto 3 secondi
                case "rotto": s.rotto = True
                case "abbina": s.stato["assistente"].update(abbinato=True, collegato=True)
            return self.rispondi(200)
        if time.time() < s.sparita:
            self.close_connection = True
            return self.connection.close()
        if not url.path.startswith("/api/"):
            gz, _, info = costruisci.costruisci()
            return self.rispondi(200, gz, "text/html; charset=utf-8", Content_Encoding="gzip", Content_Security_Policy=info["csp"], ETag=info["etag"], X_Content_Type_Options="nosniff")
        corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if self.command != "GET" else b""
        cosa, nuova = f"{self.command} {url.path[5:]}", s.stato["configurazione"]
        if cosa == "POST accesso":
            return self.accesso(json.loads(corpo))
        m = re.search(r"sid=(\w+)", self.headers.get("Cookie") or "")
        csrf = s.sessioni.get(m[1]) if m else None
        if not csrf and not nuova:
            return self.rispondi(401, {"errore": "sessione", "nome": s.conf["generale"]["nome"]})
        csrf = csrf or "nuova"
        if self.command != "GET" and self.headers.get("X-CSRF") != csrf:
            return self.rispondi(403, {"errore": "csrf", "messaggio": "Ricarica la pagina."})
        if cosa == "GET vivo":
            return self.vivo()
        self.api(cosa, corpo, csrf)

    do_GET = do_POST = do_PATCH = do_DELETE = gestisci

    def apri(self):
        sid, csrf = f"{random.getrandbits(64):x}", f"{random.getrandbits(64):x}"
        self.scheda.sessioni[sid] = csrf
        return csrf, {"Set_Cookie": f"sid={sid}; HttpOnly; SameSite=Strict; Path=/"}

    def accesso(self, c):
        s = self.scheda
        if c.get("password") == PASSWORD:
            s.sbagliate = 0
            csrf, testate = self.apri()
            return self.rispondi(200, {"csrf": csrf}, **testate)
        s.sbagliate += 1
        if s.sbagliate >= 5:
            s.sbagliate = 0
            return self.rispondi(429, {"errore": "attesa", "attesa_s": 5})
        self.rispondi(401, {"errore": "password", "tentativi_rimasti": 5 - s.sbagliate})

    def api(self, cosa, corpo, csrf):
        s = self.scheda
        c = json.loads(corpo) if corpo[:1] == b"{" else {}
        match cosa:
            case "GET stato": self.rispondi(200, s.foto(csrf))
            case "GET config": self.rispondi(200, s.conf)
            case "PATCH config": self.configura(c)
            case "GET reti":
                time.sleep(.4)
                self.rispondi(200, {"in_corso": False, "reti": [dict(zip(("ssid", "rssi", "protetta"), r)) for r in RETI]})
            case "POST assistente/abbina":
                if not s.conf["assistente"]["indirizzo"]:
                    return self.rispondi(409, {"errore": "assistente", "messaggio": "Prima scrivi l'indirizzo di Home Assistant."})
                self.rispondi(200, {"codice": "482615", "scade_s": 300})
            case "DELETE assistente/abbina":
                s.stato["assistente"].update(abbinato=False, collegato=False)
                self.rispondi(200)
            case "GET bluetooth": self.rispondi(200, {"in_corso": False, "dispositivi": ESTERNI})
            case "POST bluetooth":
                s.stato["bluetooth"].update(collegato=c["id"] == "a1", nome="Cassa del salotto" if c["id"] == "a1" else None, errore=None if c["id"] == "a1" else "L’altro altoparlante ha rifiutato.")
                self.rispondi(202)
            case "DELETE bluetooth":
                s.stato["bluetooth"].update(collegato=False, nome=None)
                self.rispondi(200)
            case "POST chiedi":
                threading.Thread(target=s.dialogo, args=(c["testo"],), daemon=True).start()
                self.rispondi(202)
            case "POST comando": self.comando(c)
            case "POST aggiorna":
                if len(corpo) < 1000:
                    return self.rispondi(400, {"errore": "file", "messaggio": "Il file è rovinato o incompleto. Scaricalo di nuovo."})
                s.stato["versione"] = "1.1.0"
                s.stato["aggiornamento"] = {"in_prova": True, "annullato": False, "modelli": True}
                self.rispondi(200)
                s.riavvia(motivo="aggiornamento")
            case "POST aggiorna/modelli":
                if len(corpo) < 40:
                    return self.rispondi(400, {"errore": "aggiornamento", "messaggio": "Il file dei modelli ha una grandezza sbagliata."})
                self.rispondi(200)
                s.riavvia(motivo="aggiornamento")
            case "GET registro":
                righe = [(.3, "I", "sistema", "Avvio, versione 1.0.0"), (2.1, "I", "rete", "Collegato, segnale -58"), (2.9, "W", "orologio", "Ora non ancora ricevuta, riprovo"),
                         (4.2, "I", "assistente", "Pronto"), (91.7, "E", "voce", "Il microfono 4 non risponde"), (93.0, "I", "voce", "Uso gli altri tre")]
                self.rispondi(200, {"righe": [dict(zip(("s", "livello", "modulo", "testo"), r)) for r in righe]})
            case "GET diagnosi": self.rispondi(200, s.foto(""), Content_Disposition='attachment; filename="h-buddy-diagnosi.json"')
            case "POST uscita":
                s.sessioni.clear()
                self.rispondi(200)
            case _: self.rispondi(404, {"errore": "non_trovato", "messaggio": "Questa funzione non c’è."})

    def comando(self, c):
        s = self.scheda
        match c.get("azione"):
            case "tasto":
                audio, ora = s.stato["audio"], s.stato["stato"]
                esito = "muto" if audio["muto"] else "senza_microfoni" if not any(audio["microfoni"]) else {"riposo": "ascolta", "ascolto": "annullato", "pensa": "fermato", "parla": "fermato"}.get(ora, "occupato")
                s.stato["stato"] = {"ascolta": "ascolto", "annullato": "riposo", "fermato": "riposo"}.get(esito, ora)
                return self.rispondi(200, {"esito": esito})
            case "muto":
                if s.rotto:
                    return self.rispondi(503, {"errore": "muto", "messaggio": "Non sono riuscito a spegnere i microfoni."})
                s.stato["audio"]["muto"] = c["attivo"]
                s.stato["stato"] = "muto" if c["attivo"] else "riposo"
                return self.rispondi(200, {"muto": c["attivo"]})
            case "volume": s.stato["audio"]["volume"] = s.conf["audio"]["volume"] = c["valore"]
            case "musica_pausa" | "musica_riprendi" | "musica_ferma" as m: s.stato["musica"]["stato"] = {"musica_pausa": "pausa", "musica_riprendi": "suona"}.get(m, "ferma")
            case "ferma": s.stato["stato"] = "riposo"
            case "ripristina" if c.get("password") != PASSWORD:
                return self.rispondi(400, {"errore": "password", "messaggio": "La password non è giusta."})
        self.rispondi(200)
        if c.get("azione") in ("riavvia", "ripristina"):
            s.riavvia()

    def configura(self, c):
        s, errori = self.scheda, {}
        indirizzo = c.get("assistente", {}).get("indirizzo")
        if indirizzo and not re.fullmatch(r"https://[A-Za-z0-9][A-Za-z0-9.-]*(:\d+)?", indirizzo):
            errori["assistente.indirizzo"] = "Scrivi un indirizzo come https://casa.esempio.it, senza altro dopo."
        if c.get("mqtt", {}).get("indirizzo") == "sbagliato":
            errori["mqtt.indirizzo"] = "Questo indirizzo non è scritto bene."
        if c.get("accesso", {}).get("password_attuale", PASSWORD) != PASSWORD:
            errori["accesso.password_attuale"] = "La password di adesso non è giusta."
        if errori:
            return self.rispondi(400, {"errore": "campi", "errori": errori})
        for sez, campi in c.items():
            for k, v in campi.items():
                if k != "password_attuale":
                    s.conf[sez][k] = {"impostata": bool(v)} if (sez, k) in SEGRETI else v
        quanti = s.conf["audio"].get("microfoni_usati", 2)
        s.stato["audio"]["usati"] = [i < quanti for i in range(len(s.stato["audio"]["microfoni"]))]
        s.stato["mqtt"]["attivo"] = s.conf["mqtt"]["attivo"]
        testate, r = {}, {"riavvio_necessario": "nome_host" in c.get("rete", {}), "errori": {}}
        if s.stato["configurazione"]:
            r["csrf"], testate = self.apri()
            s.stato.update(configurazione=False, stato="senza_rete")
            s.stato["rete"]["errore"] = None
            giusta = c["rete"]["password"] != "sbagliata"

            def esito():
                time.sleep(2)
                if giusta:
                    s.stato["rete"].update(collegata=True, ssid=c["rete"]["ssid"], ip="192.168.1.60", errore=None)
                    s.stato["stato"] = "riposo"
                else:
                    s.stato["rete"]["errore"] = "password"
                    s.stato.update(configurazione=True, stato="configurazione")
            threading.Thread(target=esito, daemon=True).start()
        self.rispondi(200, r, **testate)

    def vivo(self):
        chiave = base64.b64encode(hashlib.sha1((self.headers["Sec-WebSocket-Key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        self.connection.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {chiave}\r\n\r\n".encode())
        self.scheda.vivi.add(self.connection)
        try:
            while time.time() >= self.scheda.sparita and (d := self.connection.recv(512)) and d[0] & 15 != 8:
                pass
        except OSError:
            pass
        self.scheda.vivi.discard(self.connection)
        try:
            self.connection.sendall(b"\x88\x00")
        except OSError:
            pass
        self.close_connection = True


def main():
    porta, scena = int(sys.argv[1]) if len(sys.argv) > 1 else 8088, sys.argv[2] if len(sys.argv) > 2 else "casa"
    Porta.scheda = Scheda(scena)
    server = ThreadingHTTPServer(("127.0.0.1", porta), Porta)
    server.daemon_threads = True
    server.handle_error = lambda *_: None  # il browser che chiude a metà non è un errore

    def batti():
        while True:
            time.sleep(.1)
            if time.time() < Porta.scheda.sparita:
                for s in list(Porta.scheda.vivi):
                    s.shutdown(socket.SHUT_RDWR)
                    Porta.scheda.vivi.discard(s)
            elif Porta.scheda.vivi:
                Porta.scheda.misura()
    threading.Thread(target=batti, daemon=True).start()
    print(f"http://127.0.0.1:{porta}  scena: {scena}  password: {PASSWORD}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
