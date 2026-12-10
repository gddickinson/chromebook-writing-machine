"""Where are we? A USB GPS (NMEA at 115200 baud, as in pyNav) when plugged in; otherwise an estimate from the
internet address (ipapi.co, cached for 6 hours), clearly marked as approximate.

Locator().start() runs a background thread; Locator.fix() -> dict or None:
  lat, lon, source ("gps" | "ip"), and for GPS: quality (0 none, 1 GPS, 2 DGPS...), sats, hdop, alt (m),
  speed_kmh, course, time (UTC hh:mm:ss), port; for IP: place (city, region, country).
parse_nmea(line) is separate so it can be tested without a device.
"""
import glob, json, os, threading, time, urllib.request
from functools import reduce

PORTS = ("/dev/ttyUSB*", "/dev/ttyACM*")
BAUD = 115200
IP_CACHE = os.path.expanduser("~/.cache/ghost_map/ip.json")
IP_URL = "https://ipapi.co/json/"


def _checksum_ok(line):
    if "*" not in line:
        return True
    body, _, given = line[1:].partition("*")
    calc = reduce(lambda a, c: a ^ ord(c), body, 0)
    try:
        return calc == int(given[:2], 16)
    except ValueError:
        return False


def _deg(value, hemi):
    """NMEA ddmm.mmmm (or dddmm.mmmm) -> signed degrees."""
    if not value:
        return None
    dot = value.index(".") if "." in value else len(value)
    deg = float(value[:dot - 2]) + float(value[dot - 2:]) / 60
    return -deg if hemi in ("S", "W") else deg


def parse_nmea(line):
    """One NMEA sentence -> dict of what it tells us (may be empty)."""
    line = line.strip()
    if not line.startswith("$") or not _checksum_ok(line):
        return {}
    f = line.split("*")[0].split(",")
    kind = f[0][3:]
    out = {}
    try:
        if kind == "RMC" and len(f) > 8:
            if f[2] == "A":
                out.update(lat=_deg(f[3], f[4]), lon=_deg(f[5], f[6]))
                out["speed_kmh"] = float(f[7]) * 1.852 if f[7] else 0.0
                out["course"] = float(f[8]) if f[8] else None
            else:
                out["quality"] = 0
            if f[1]:
                out["time"] = f"{f[1][0:2]}:{f[1][2:4]}:{f[1][4:6]}"
        elif kind == "GGA" and len(f) > 9:
            out["quality"] = int(f[6] or 0)
            out["sats"] = int(f[7] or 0)
            out["hdop"] = float(f[8]) if f[8] else None
            out["alt"] = float(f[9]) if f[9] else None
            if out["quality"] > 0:
                out.update(lat=_deg(f[2], f[3]), lon=_deg(f[4], f[5]))
    except (ValueError, IndexError):
        return {}
    return {k: v for k, v in out.items() if v is not None or k == "course"}


class Locator:
    def __init__(self):
        self.lock = threading.Lock()
        self.gps, self.ip, self.port = {}, None, None
        self.gps_seen = 0.0
        self.running = True

    def start(self):
        threading.Thread(target=self._gps_loop, daemon=True).start()
        threading.Thread(target=self._ip_once, daemon=True).start()
        return self

    def stop(self):
        self.running = False

    def fix(self):
        with self.lock:
            fresh = time.time() - self.gps_seen < 5
            if fresh and self.gps.get("lat") is not None and self.gps.get("quality", 1) > 0:
                return dict(self.gps, source="gps", port=self.port)
            if self.port and fresh:                      # GPS plugged in but no fix yet
                waiting = dict(self.ip or {}, source="ip" if self.ip else "none")
                waiting.update(gps_waiting=True, sats=self.gps.get("sats", 0), port=self.port)
                return waiting
            return dict(self.ip, source="ip") if self.ip else None

    # --- GPS ------------------------------------------------------------------------------
    def _gps_loop(self):
        try:
            import serial
        except ImportError:
            return
        while self.running:
            ports = [p for pat in PORTS for p in sorted(glob.glob(pat))]
            for port in ports:
                try:
                    with serial.Serial(port, BAUD, timeout=1.5) as s:
                        self._read(s, port)
                except (OSError, serial.SerialException):
                    pass
            with self.lock:
                self.port = None
            time.sleep(3)

    def _read(self, s, port):
        quiet_since = time.time()
        while self.running:
            raw = s.readline()
            line = raw.decode("ascii", errors="replace")
            info = parse_nmea(line)
            if info:
                quiet_since = time.time()
                with self.lock:
                    self.port = port
                    self.gps.update(info)
                    self.gps_seen = time.time()
            elif time.time() - quiet_since > 6:              # not a GPS (or unplugged): try others
                return

    # --- internet estimate ----------------------------------------------------------------------
    def _ip_once(self):
        try:
            cached = json.load(open(IP_CACHE))
            if time.time() - cached["when"] < 6 * 3600:
                with self.lock:
                    self.ip = cached["fix"]
                return
        except (OSError, ValueError, KeyError):
            pass
        try:
            req = urllib.request.Request(IP_URL, headers={"User-Agent": "ghost-map"})
            d = json.loads(urllib.request.urlopen(req, timeout=8).read().decode())
            place = ", ".join(x for x in (d.get("city"), d.get("region"), d.get("country_name")) if x)
            fix = {"lat": float(d["latitude"]), "lon": float(d["longitude"]), "place": place}
        except (OSError, ValueError, KeyError, TypeError):
            return
        with self.lock:
            self.ip = fix
        os.makedirs(os.path.dirname(IP_CACHE), exist_ok=True)
        json.dump({"when": time.time(), "fix": fix}, open(IP_CACHE, "w"))
