"""
OBD-II communication for ELM327-compatible adapters (USB or Bluetooth COM port):
auto-detection, fast multi-PID polling, codes, freeze frame, module/calibration info,
plus a simulator with demo vehicles from all four brands (J1850 VPW and CAN).

Everything here is READ-ONLY except mode 04 (clear codes), which the UI confirms first.
"""
import math
import random
import re
import time

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    serial = None
    list_ports = None


class OBDError(Exception):
    pass


# --------------------------------------------------------------------------------------
# Port discovery
# --------------------------------------------------------------------------------------
def list_serial_ports():
    """[(device, description, kind, usable)] kind: usb / bluetooth / other."""
    out = []
    if list_ports is None:
        return out
    for p in list_ports.comports():
        hwid = (p.hwid or "").upper()
        desc = p.description or ""
        if "BTHENUM" in hwid or "BLUETOOTH" in desc.upper():
            kind = "bluetooth"
            # Windows makes an 'incoming' and an 'outgoing' port per paired device; the incoming one
            # has an all-zero device address and never talks to the adapter.
            usable = not re.search(r"&0{12}_", hwid)
        elif "USB" in hwid or any(k in desc.upper() for k in ("USB", "CH340", "FTDI", "CP210", "PL2303")):
            kind, usable = "usb", True
        else:
            kind, usable = "other", True
        out.append((p.device, desc, kind, usable))
    return out


def _port_rank(entry):
    dev, desc, kind, usable = entry
    d = desc.upper()
    score = 0
    if any(k in d for k in ("OBD", "ELM", "OBDLINK", "VLINK", "STN")):
        score -= 10
    score += {"usb": 0, "bluetooth": 1, "other": 3}[kind]
    return score


# --------------------------------------------------------------------------------------
# Transports
# --------------------------------------------------------------------------------------
class SerialTransport:
    def __init__(self, port, baud):
        if serial is None:
            raise OBDError("pyserial is not installed (pip install pyserial).")
        try:
            self.ser = serial.Serial(port, baud, timeout=0.03, write_timeout=3)
        except Exception as e:
            raise OBDError(f"Could not open {port}: {e}")
        self.port, self.baud = port, baud
        self.name = f"{port} @ {baud}"

    def write_read(self, cmd, timeout=5.0):
        try:
            self.ser.reset_input_buffer()
            self.ser.write((cmd + "\r").encode("ascii"))
        except Exception as e:
            raise OBDError(f"Adapter disconnected ({e})")
        buf = b""
        end = time.time() + timeout
        while time.time() < end:
            try:
                chunk = self.ser.read(512)
            except Exception as e:
                raise OBDError(f"Adapter disconnected ({e})")
            if chunk:
                buf += chunk
                if b">" in buf:
                    break
        else:
            raise OBDError(f"Timeout waiting for reply to '{cmd}'")
        return buf.decode("ascii", errors="ignore").replace(">", "")

    def close(self):
        try:
            self.ser.close()
        except Exception:
            pass


def probe(device, baud, kind, log=lambda s: None):
    """Open a port and check an ELM327-compatible adapter answers. Returns transport or None."""
    try:
        t = SerialTransport(device, baud)
    except OBDError as e:
        log(f"   {device}: {e}")
        return None
    try:
        t.ser.write(b"\r")
        time.sleep(0.1)
        for cmd in ("ATZ", "ATI"):
            try:
                r = t.write_read(cmd, timeout=2.5 if kind == "bluetooth" else 1.5)
            except OBDError:
                r = ""
            if re.search(r"ELM|STN|OBD|V\d\.\d", r.upper()):
                log(f"   {device} @ {baud}: found '{r.strip().splitlines()[-1] if r.strip() else 'adapter'}'")
                return t
    except Exception as e:
        log(f"   {device}: {e}")
    t.close()
    return None


def auto_detect(preferred=None, log=lambda s: None, progress=lambda s: None):
    """Try the last-good port first, then every likely port and baud. Returns transport."""
    ports = [p for p in list_serial_ports() if p[3]]
    if not ports:
        raise OBDError("No USB or Bluetooth COM ports found. Plug in the adapter (USB) or pair it in "
                       "Windows Bluetooth settings first.")
    ports.sort(key=_port_rank)
    candidates = []
    if preferred:
        for dev, desc, kind, _ in ports:
            if dev == preferred.get("port"):
                candidates.append((dev, desc, kind, [preferred.get("baud", 38400)]))
    for dev, desc, kind, _ in ports:
        # Bluetooth SPP ignores baud rate; USB adapters need the right one
        bauds = [38400] if kind == "bluetooth" else [38400, 115200, 9600, 230400, 500000]
        candidates.append((dev, desc, kind, bauds))
    tried = set()
    for dev, desc, kind, bauds in candidates:
        for baud in bauds:
            if (dev, baud) in tried:
                continue
            tried.add((dev, baud))
            progress(f"Trying {dev} ({desc[:40]}) at {baud}...")
            t = probe(dev, baud, kind, log)
            if t:
                return t
    raise OBDError("No OBD-II adapter answered on any port.\n\n"
                   "- USB: make sure the driver is installed (CH340/FTDI).\n"
                   "- Bluetooth: pair it in Windows first (PIN 1234 or 0000) and make sure it's powered "
                   "(plugged into the vehicle).\n- Bluetooth LE-only adapters (no COM port) aren't supported.")


# --------------------------------------------------------------------------------------
# PID definitions: pid -> (name, unit, nbytes, decoder). Values in metric; UI converts.
# --------------------------------------------------------------------------------------
def _u16(d):
    return d[0] * 256 + d[1]


PIDS = {
    0x04: ("Engine load", "%", 1, lambda d: d[0] * 100 / 255),
    0x05: ("Coolant temp", "C", 1, lambda d: d[0] - 40),
    0x06: ("Short fuel trim B1", "%", 1, lambda d: (d[0] - 128) * 100 / 128),
    0x07: ("Long fuel trim B1", "%", 1, lambda d: (d[0] - 128) * 100 / 128),
    0x08: ("Short fuel trim B2", "%", 1, lambda d: (d[0] - 128) * 100 / 128),
    0x09: ("Long fuel trim B2", "%", 1, lambda d: (d[0] - 128) * 100 / 128),
    0x0A: ("Fuel pressure", "kPa", 1, lambda d: d[0] * 3),
    0x0B: ("Intake manifold pressure", "kPa", 1, lambda d: d[0]),
    0x0C: ("Engine RPM", "rpm", 2, lambda d: _u16(d) / 4),
    0x0D: ("Vehicle speed", "km/h", 1, lambda d: d[0]),
    0x0E: ("Ignition timing advance", "deg", 1, lambda d: d[0] / 2 - 64),
    0x0F: ("Intake air temp", "C", 1, lambda d: d[0] - 40),
    0x10: ("Mass air flow", "g/s", 2, lambda d: _u16(d) / 100),
    0x11: ("Throttle position", "%", 1, lambda d: d[0] * 100 / 255),
    0x14: ("O2 sensor B1S1 (upstream)", "V", 2, lambda d: d[0] / 200),
    0x18: ("O2 sensor B2S1 (upstream)", "V", 2, lambda d: d[0] / 200),
    0x15: ("O2 sensor B1S2 (downstream)", "V", 2, lambda d: d[0] / 200),
    0x19: ("O2 sensor B2S2 (downstream)", "V", 2, lambda d: d[0] / 200),
    0x1F: ("Run time since start", "s", 2, lambda d: _u16(d)),
    0x21: ("Distance with MIL on", "km", 2, lambda d: _u16(d)),
    0x23: ("Fuel rail pressure (diesel)", "kPa", 2, lambda d: _u16(d) * 10),
    0x2C: ("Commanded EGR", "%", 1, lambda d: d[0] * 100 / 255),
    0x2D: ("EGR error", "%", 1, lambda d: (d[0] - 128) * 100 / 128),
    0x2F: ("Fuel level", "%", 1, lambda d: d[0] * 100 / 255),
    0x30: ("Warm-ups since codes cleared", "", 1, lambda d: d[0]),
    0x31: ("Distance since codes cleared", "km", 2, lambda d: _u16(d)),
    0x33: ("Barometric pressure", "kPa", 1, lambda d: d[0]),
    0x3C: ("Catalyst temp B1S1", "C", 2, lambda d: _u16(d) / 10 - 40),
    0x3E: ("Catalyst temp B2S1", "C", 2, lambda d: _u16(d) / 10 - 40),
    0x42: ("Control module voltage", "V", 2, lambda d: _u16(d) / 1000),
    0x45: ("Relative throttle position", "%", 1, lambda d: d[0] * 100 / 255),
    0x46: ("Ambient air temp", "C", 1, lambda d: d[0] - 40),
    0x49: ("Accelerator pedal D", "%", 1, lambda d: d[0] * 100 / 255),
    0x4C: ("Commanded throttle actuator", "%", 1, lambda d: d[0] * 100 / 255),
    0x5C: ("Engine oil temp", "C", 1, lambda d: d[0] - 40),
    0x5E: ("Engine fuel rate", "L/h", 2, lambda d: _u16(d) / 20),
    0x61: ("Driver demand torque", "%", 1, lambda d: d[0] - 125),
    0x62: ("Actual engine torque", "%", 1, lambda d: d[0] - 125),
}
BOOST = "boost"  # derived: MAP - baro

MODULE_NAMES = {"7E8": "Engine", "7E9": "Transmission", "7EA": "Module 7EA",
                "7EB": "Module 7EB", "7EC": "Module 7EC", "ECU": "Engine"}

MONITORS_SPARK = ["Catalyst", "Heated catalyst", "EVAP system", "Secondary air",
                  "A/C refrigerant", "O2 sensor", "O2 sensor heater", "EGR/VVT system"]
MONITORS_DIESEL = ["NMHC catalyst", "NOx/SCR", "-", "Boost pressure", "-",
                   "Exhaust gas sensor", "PM filter (DPF)", "EGR/VVT system"]


def decode_dtc(b1, b2):
    return f"{'PCBU'[b1 >> 6]}{(b1 >> 4) & 3}{b1 & 0xF:X}{b2:02X}"


# --------------------------------------------------------------------------------------
# Simulator
# --------------------------------------------------------------------------------------
_J1850_GAS = {0x01, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x11,
              0x13, 0x14, 0x15, 0x18, 0x19, 0x1C}
_J1850_24V = {0x05, 0x0C, 0x0D, 0x0F, 0x11, 0x1C}
_CAN_GAS = {0x01, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x11,
            0x13, 0x15, 0x19, 0x1C, 0x1F, 0x20, 0x21, 0x2F, 0x30, 0x31, 0x33, 0x3C, 0x3E, 0x40,
            0x42, 0x45, 0x46, 0x47, 0x49, 0x4A, 0x4C}
_CAN_DIESEL = {0x01, 0x04, 0x05, 0x0B, 0x0C, 0x0D, 0x0F, 0x1C, 0x1F, 0x20, 0x21, 0x23, 0x2C, 0x2D,
               0x2F, 0x30, 0x31, 0x33, 0x40, 0x42, 0x46, 0x49, 0x4A, 0x5C, 0x5E, 0x60, 0x61, 0x62}

# proto: "j1850" = answers like a 1996-2007 Dodge (no VIN); "can" = 2008+ CAN truck with a VIN;
# "none" = vehicle never answers (OBD-I, HD exempt, 12-valve). sgw = Secure Gateway blocks clearing codes.
# VINs are made-up examples (serial 000000), not real trucks.
SIM_PROFILES = {
    "1995 Ram 1500 5.2L (OBD-I)": dict(proto="none", year=1995, model="1500", engine="5.2", diesel=False),
    "1996 Ram 1500 3.9L V6": dict(proto="j1850", year=1996, model="1500", engine="3.9", diesel=False,
                                  pids=_J1850_GAS, stored=[], pending=[], ltft=(2.0, -1.0), volts=12.8),
    "1999 Ram 1500 5.2L Magnum V8": dict(proto="j1850", year=1999, model="1500", engine="5.2", diesel=False,
                                         pids=_J1850_GAS, stored=["P0303", "P0441"], pending=[],
                                         ltft=(12.0, 11.0), volts=13.9),
    "2000 Ram 2500 5.9L Cummins 24-valve": dict(proto="j1850", year=2000, model="2500", engine="5.9cum24",
                                                diesel=True, pids=_J1850_24V, stored=["P0216", "P1693"],
                                                pending=[], volts=14.0),
    "2005 Ram 1500 4.7L V8": dict(proto="j1850", year=2005, model="1500", engine="4.7", diesel=False,
                                  pids=_J1850_GAS, stored=["P0300"], pending=["P0456"], ltft=(4.0, 3.0),
                                  volts=14.0),
    "2006 Ram 2500 5.9L Cummins common-rail": dict(proto="j1850", year=2006, model="2500", engine="5.9cr",
                                                   diesel=True, pids=_J1850_24V | {0x04, 0x0B, 0x23},
                                                   stored=["P0087"], pending=[], volts=14.1),
    "2010 Ram 1500 4.7L V8": dict(proto="can", vin="1D7RV1GP0AS000000", year=2010, model="1500", engine="4.7",
                                  diesel=False, stored=["P0128"], pending=[], permanent=[],
                                  ltft=(4.0, -2.0), volts=14.1, cold=True),
    "2012 Ram 1500 5.7L HEMI": dict(proto="can", vin="1C6RD7LT0CS000000", year=2012, model="1500", engine="5.7",
                                    diesel=False, stored=["P0300"], pending=["P0456"], permanent=["P0300"],
                                    ltft=(3.0, 2.0), volts=12.9),
    "2015 Ram 1500 3.6L Pentastar": dict(proto="can", vin="1C6RR7FG0FS000000", year=2015, model="1500",
                                         engine="3.6", diesel=False, stored=["P0171", "P0456"], pending=["P0304"],
                                         permanent=["P0171"], ltft=(14.0, 6.0), volts=13.4),
    "2016 Ram 1500 3.0L EcoDiesel": dict(proto="can", vin="1C6RR7GM0GS000000", year=2016, model="1500",
                                         engine="3.0", diesel=True, stored=[], pending=[], permanent=[], volts=13.9),
    "2017 Ram 2500 6.7L Cummins": dict(proto="can", vin="3C6UR5DL0HG000000", year=2017, model="2500",
                                       engine="6.7", diesel=True, stored=["P2463"], pending=["P0471"],
                                       permanent=[], volts=14.0),
    "2021 Ram 1500 5.7L HEMI eTorque": dict(proto="can", vin="1C6SRFFT0MN000000", year=2021, model="1500",
                                            engine="5.7", diesel=False, stored=["P0456"], pending=[],
                                            permanent=[], ltft=(2.0, 1.0), volts=14.2, sgw=True),
    "1998 Jeep Cherokee 4.0L I6": dict(proto="j1850", make="Jeep", year=1998, model="Cherokee", engine="4.0i6",
                                       diesel=False, pids=_J1850_GAS, stored=["P0171", "P0442"], pending=[],
                                       ltft=(13.0, 12.0), volts=13.8),
    "2003 Dodge Neon SRT-4 2.4L turbo": dict(proto="j1850", make="Dodge", year=2003, model="Neon", engine="2.4t",
                                             diesel=False, pids=_J1850_GAS | {0x0B}, stored=["P0300"], pending=[],
                                             ltft=(3.0, 2.0), volts=14.0),
    "2004 Chrysler Concorde 2.7L V6": dict(proto="j1850", make="Chrysler", year=2004, model="Concorde", engine="2.7",
                                           diesel=False, pids=_J1850_GAS, stored=["P0128"], pending=[],
                                           ltft=(1.0, 2.0), volts=14.1),
    "2010 Chrysler Town & Country 3.8L V6": dict(proto="can", make="Chrysler", vin="2A4RR5D10AR000000", year=2010,
                                                 model="Town & Country", engine="3.8", diesel=False, stored=["P0456"],
                                                 pending=[], permanent=[], ltft=(4.0, 3.0), volts=14.0),
    "2014 Jeep Grand Cherokee 5.7L HEMI": dict(proto="can", make="Jeep", vin="1C4RJFBT0EC000000", year=2014,
                                               model="Grand Cherokee", engine="5.7", diesel=False, stored=["P0300"],
                                               pending=[], permanent=[], ltft=(2.0, 3.0), volts=13.9),
    "2017 Dodge Charger 3.6L V6": dict(proto="can", make="Dodge", vin="2C3CDXHG0HH000000", year=2017,
                                       model="Charger", engine="3.6", diesel=False, stored=[], pending=[],
                                       permanent=[], ltft=(1.0, 2.0), volts=14.2),
    "2016 Jeep Renegade 2.4L Tigershark": dict(proto="can", make="Jeep", vin="ZACCJBBT0GP000000", year=2016,
                                               model="Renegade", engine="ts", diesel=False, stored=["P0304"],
                                               pending=[], permanent=["P0304"], ltft=(3.0, 3.0), volts=14.1),
    "2020 Chrysler Pacifica 3.6L V6": dict(proto="can", make="Chrysler", vin="2C4RC1BG0LR000000", year=2020,
                                           model="Pacifica", engine="3.6", diesel=False, stored=["P0456"], pending=[],
                                           permanent=[], ltft=(2.0, 1.0), volts=14.3, sgw=True),
    "2022 Jeep Wrangler 2.0L turbo": dict(proto="can", make="Jeep", vin="1C4HJXDN0NW000000", year=2022,
                                          model="Wrangler", engine="2.0t", diesel=False, stored=["P0299"], pending=[],
                                          permanent=[], ltft=(1.0, 2.0), volts=14.3, sgw=True, boost=True),
    "2025 Ram 1500 3.0L Hurricane": dict(proto="can", vin="1C6SRFLX0SN000000", year=2025, model="1500",
                                         engine="3.0h", diesel=False, stored=[], pending=[], permanent=[],
                                         ltft=(1.0, -1.0), volts=14.4, sgw=True, boost=True),
}


class SimulatedTransport:
    """Behaves like an ELM327 plugged into a Dodge, Ram, Chrysler or Jeep (several profiles)."""

    def __init__(self, profile="2015 Ram 1500 3.6L Pentastar"):
        p = SIM_PROFILES[profile]
        self.name = f"DEMO: {profile}"
        self.port, self.baud = "DEMO", 0
        self.t0 = time.time()
        self.headers, self.spaces, self.echo = False, True, True
        self.p = p
        self.diesel = p["diesel"]
        self.stored, self.pending = list(p.get("stored", [])), list(p.get("pending", []))
        self.permanent = list(p.get("permanent", []))
        self.can = p["proto"] == "can"
        self.vin = p.get("vin")  # J1850 vehicles in the demo don't report a VIN, like most real ones
        self.supported = p.get("pids") or (_CAN_DIESEL if self.diesel else _CAN_GAS)
        self.p.setdefault("volts", 12.6)

    def _state(self):
        t = time.time() - self.t0
        target = 72 if self.p.get("cold") else 96
        coolant = min(target, 35 + t * 1.2)
        driving = t > 25 and (t // 30) % 2 == 1
        idle = 750 if self.diesel else 680
        if driving:
            speed = 55 + 25 * math.sin(t / 9)
            rpm = (1100 if self.diesel else 1300) + speed * 12 + random.uniform(-40, 40)
            load, tps = 38 + random.uniform(-5, 5), 18 + random.uniform(-2, 2)
            map_kpa = 150 if (self.diesel or self.p.get("boost")) else 55
        else:
            rough = 110 if "P0300" in self.stored else 70
            speed = 0
            rpm = idle + random.uniform(-rough, rough) + (60 if coolant < 60 else 0)
            load, tps, map_kpa = 22 + random.uniform(-2, 2), 12.5, (102 if self.diesel else 33)
        return dict(t=t, coolant=coolant, speed=speed, rpm=rpm, load=load, tps=tps, map=map_kpa)

    def _fmt(self, data, header):
        sep = " " if self.spaces else ""
        line = sep.join("%02X" % b for b in data)
        return (header + sep + line) if self.headers else line

    def _frames(self, payload, header="7E8"):
        if self.p["proto"] == "j1850":
            return [self._fmt(payload, "486B10")]  # J1850: no CAN framing bytes
        if len(payload) <= 7:
            return [self._fmt([len(payload)] + payload, header)]
        out = [self._fmt([0x10 | (len(payload) >> 8), len(payload) & 0xFF] + payload[:6], header)]
        rest, seq = payload[6:], 1
        while rest:
            chunk, rest = rest[:7], rest[7:]
            out.append(self._fmt([0x20 | (seq & 0xF)] + chunk + [0] * (7 - len(chunk)), header))
            seq += 1
        return out

    @staticmethod
    def _dtc_bytes(code):
        first = ("PCBU".index(code[0]) << 6) | (int(code[1]) << 4) | int(code[2], 16)
        return [first, int(code[3:5], 16)]

    def _bitmask(self, base):
        val = 0
        for i in range(32):
            if (base + i + 1) in self.supported:
                val |= 1 << (31 - i)
        return list(val.to_bytes(4, "big"))

    def _pid_bytes(self, pid, s):
        l1, l2 = self.p.get("ltft", (0, 0))
        stored = self.stored
        tbl = {
            0x01: lambda: [(0x80 if stored else 0) | len(stored), 0x0F if self.diesel else 0x07,
                           0xC2 if self.diesel else 0x65, 0x40 if (self.diesel and stored) else (0x04 if stored else 0)],
            0x04: lambda: [int(s["load"] * 2.55)],
            0x05: lambda: [int(s["coolant"] + 40)],
            0x06: lambda: [int(128 + random.uniform(-4, 4) * 1.28)],
            0x07: lambda: [int(128 + l1 * 1.28)],
            0x08: lambda: [int(128 + random.uniform(-4, 4) * 1.28)],
            0x09: lambda: [int(128 + l2 * 1.28)],
            0x0B: lambda: [int(s["map"])],
            0x0C: lambda: list(int(s["rpm"] * 4).to_bytes(2, "big")),
            0x0D: lambda: [int(s["speed"])],
            0x0E: lambda: [int((12 + random.uniform(-3, 3) + 64) * 2)],
            0x0F: lambda: [int(min(45, 22 + s["t"] * 0.05) + 40)],
            0x11: lambda: [int(s["tps"] * 2.55)],
            0x14: lambda: [int(random.uniform(0.1, 0.9) * 200), 0xFF],
            0x18: lambda: [int(random.uniform(0.1, 0.9) * 200), 0xFF],
            0x15: lambda: [int(random.uniform(0.55, 0.75) * 200), 0xFF],
            0x19: lambda: [int(random.uniform(0.55, 0.75) * 200), 0xFF],
            0x1F: lambda: list(int(s["t"]).to_bytes(2, "big")),
            0x21: lambda: [0x00, 0x2A if stored else 0],
            0x23: lambda: list(int((30000 + s["load"] * 900) / 10).to_bytes(2, "big")),
            0x2C: lambda: [int((10 if s["speed"] else 25) * 2.55)],
            0x2D: lambda: [128 + random.randint(-3, 3)],
            0x2F: lambda: [int(0.62 * 255)],
            0x30: lambda: [12],
            0x31: lambda: [0x01, 0x90],
            0x33: lambda: [99],
            0x3C: lambda: list(int((420 + s["load"] * 6 + 40) * 10).to_bytes(2, "big")),
            0x3E: lambda: list(int((400 + 40) * 10).to_bytes(2, "big")),
            0x42: lambda: list(int((self.p["volts"] + random.uniform(-0.08, 0.08)) * 1000).to_bytes(2, "big")),
            0x45: lambda: [int(s["tps"] * 2.55)],
            0x46: lambda: [18 + 40],
            0x49: lambda: [int(s["tps"] * 2.55 + 20)],
            0x4C: lambda: [int(s["tps"] * 2.55)],
            0x5C: lambda: [int(s["coolant"] - 3 + 40)],
            0x5E: lambda: list(int((2 + s["load"] / 5) * 20).to_bytes(2, "big")),
            0x61: lambda: [int(s["load"] + 125)],
            0x62: lambda: [int(s["load"] - 2 + 125)],
        }
        return tbl[pid]() if pid in tbl else None

    def write_read(self, cmd, timeout=5.0):
        time.sleep(0.012)
        c = cmd.strip().upper().replace(" ", "")
        lines = []
        if c.startswith("AT"):
            if c == "ATZ":
                self.headers, self.spaces, self.echo = False, True, True
                lines = ["", "ELM327 v1.5 (DEMO)"]
            elif c == "ATI":
                lines = ["ELM327 v1.5 (DEMO)"]
            elif c == "ATRV":
                lines = [f"{self.p['volts']:.1f}V"]
            elif c == "ATDPN":
                lines = ["A6" if self.can else "A2"]
            elif c == "ATDP":
                lines = ["AUTO, ISO 15765-4 (CAN 11/500)" if self.can else "AUTO, SAE J1850 VPW"]
            else:
                self.headers = {"ATH1": True, "ATH0": False}.get(c, self.headers)
                self.spaces = {"ATS0": False, "ATS1": True}.get(c, self.spaces)
                self.echo = False if c == "ATE0" else self.echo
                lines = ["OK"]
        elif self.p["proto"] == "none":
            time.sleep(0.2)
            lines = ["SEARCHING...", "UNABLE TO CONNECT"]
        else:
            s = self._state()
            mode = c[:2]
            if mode == "01" and len(c) >= 4:
                pids = [int(c[i:i + 2], 16) for i in range(2, len(c), 2)]
                if len(pids) > 1 and not self.can:
                    pids = []  # J1850: one PID per request
                if len(pids) == 1 and pids[0] in (0x00, 0x20, 0x40, 0x60):
                    lines = self._frames([0x41, pids[0]] + self._bitmask(pids[0]))
                else:
                    payload = [0x41]
                    for pid in pids:
                        d = self._pid_bytes(pid, s) if pid in self.supported else None
                        if d:
                            payload += [pid] + d
                    lines = self._frames(payload) if len(payload) > 1 else ["NO DATA"]
            elif mode == "02" and len(c) >= 4:
                pid = int(c[2:4], 16)
                if pid == 0x02:
                    data = self._dtc_bytes(self.stored[0]) if self.stored else [0, 0]
                elif self.stored and pid in (0x04, 0x05, 0x06, 0x07, 0x0B, 0x0C, 0x0D, 0x0F, 0x11) \
                        and pid in self.supported:
                    data = self._pid_bytes(pid, dict(s, coolant=88, rpm=720, speed=0, load=24))
                else:
                    data = None
                lines = self._frames([0x42, pid, 0x00] + data) if data else ["NO DATA"]
            elif self.can and mode in ("03", "07", "0A"):
                codes = {"03": self.stored, "07": self.pending, "0A": self.permanent}[mode]
                sid = int(mode, 16) + 0x40
                payload = [sid, len(codes)]
                for code in codes:
                    payload += self._dtc_bytes(code)
                lines = self._frames(payload) + self._frames([sid, 0], "7E9")
            elif mode == "04" and self.p.get("sgw"):
                lines = self._frames([0x7F, 0x04, 0x22])  # Secure Gateway: request refused
            elif self.can and mode == "04":
                self.stored, self.pending = [], []
                lines = self._frames([0x44]) + self._frames([0x44], "7E9")
            elif self.can and c == "0902":
                lines = self._frames([0x49, 0x02, 0x01] + [ord(ch) for ch in self.vin])
            elif self.can and c == "0904":
                cal = (b"68275123AC" if not self.diesel else b"68302311AB").ljust(16, b"\0")
                lines = self._frames([0x49, 0x04, 0x01] + list(cal)) + \
                    self._frames([0x49, 0x04, 0x01] + list(b"68263988AD".ljust(16, b"\0")), "7E9")
            elif self.can and c == "0906":
                lines = self._frames([0x49, 0x06, 0x01, 0x1A, 0x2B, 0x3C, 0x4D]) + \
                    self._frames([0x49, 0x06, 0x01, 0x55, 0x66, 0x77, 0x88], "7E9")
            elif self.can and c == "090A":
                lines = self._frames([0x49, 0x0A, 0x01] + list(b"ECM-EngineControl\0\0\0")) + \
                    self._frames([0x49, 0x0A, 0x01] + list(b"TCM-TransmissionCtl\0"), "7E9")
            elif mode in ("03", "07"):
                # J1850 style: up to 3 codes per line, no count byte, padded with zeros
                codes = self.stored if mode == "03" else self.pending
                sid = int(mode, 16) + 0x40
                lines = []
                for i in range(0, max(1, len(codes)), 3):
                    data = [b for code in codes[i:i + 3] for b in self._dtc_bytes(code)]
                    lines.append(self._fmt([sid] + data + [0] * (6 - len(data)), "486B10"))
            elif mode == "04":
                self.stored, self.pending = [], []
                lines = self._frames([0x44])
            else:  # J1850 demo vehicles: no permanent codes, VIN or module info
                lines = ["NO DATA"]
        return "\r".join(([cmd] if self.echo else []) + lines) + "\r\r"

    def close(self):
        pass


# --------------------------------------------------------------------------------------
# Protocol layer
# --------------------------------------------------------------------------------------
NO_ANSWER_MSG = (
    "The adapter is working, but the vehicle didn't answer.\n\n"
    "- Turn the key to RUN (or start the engine) and push the adapter all the way in.\n"
    "- If your adapter has an HS/MS switch, set it to HS.\n"
    "- Most 1994-1995 models are OBD-I and can't connect: use 'Look up a code' and the key on-off trick.\n"
    "- Many 1996-2002 2500/3500 trucks over 8,500 lb GVWR (5.9 HD, 8.0 V10) and the 12-valve Cummins "
    "aren't OBD-II emissions-certified and may not answer generic scanners at all.\n"
    "- Some cheap clone adapters don't support J1850 VPW, which most 1996-2007 Dodge, Ram, Chrysler and Jeep models use.")


class OBD:
    # 2008+ vehicles use CAN 11-bit 500k (ELM protocol 6); 1996-2007 vehicles use SAE J1850 VPW (protocol 2).
    # Fall back to the adapter's automatic search.
    PROTOCOLS = ("ATSP6", "ATSP2", "ATSP0")

    def __init__(self, transport, log=print):
        self.t = transport
        self.log = log
        self.is_can = True
        self.headers = True
        self.protocol = "?"
        self.supported = set()
        self.elm_version = ""
        self.multi_pid = True
        self.diesel = None

    def cmd(self, c, timeout=5.0):
        raw = self.t.write_read(c, timeout)
        clean = " | ".join(x.strip() for x in raw.replace("\n", "\r").split("\r") if x.strip())
        self.log(f">> {c:<10} << {clean}")
        return raw

    def connect(self, progress=lambda s: None):
        progress("Resetting adapter...")
        self.cmd("ATZ", timeout=5)
        time.sleep(0.3)
        for c in ("ATE0", "ATL0", "ATS0", "ATAT1"):
            self.cmd(c)
        ver = self._lines(self.cmd("ATI"), "ATI")
        self.elm_version = ver[0] if ver else "ELM327"
        progress("Talking to the vehicle...")
        ok = False
        for proto in self.PROTOCOLS:
            self.cmd(proto)
            raw = self.cmd("0100", timeout=15)
            if "4100" in raw.replace(" ", "") and not any(e in raw for e in ("UNABLE", "NO DATA")):
                ok = True
                break
        if not ok:
            raise OBDError(NO_ANSWER_MSG)
        dpn = self._lines(self.cmd("ATDPN"), "ATDPN")
        num = dpn[0].replace("A", "") if dpn else "6"
        self.is_can = num in ("6", "7", "8", "9")
        self.protocol = (self._lines(self.cmd("ATDP"), "ATDP") or ["?"])[0]
        self.headers = self.is_can
        self.cmd("ATH1" if self.headers else "ATH0")
        progress("Reading supported sensors...")
        self.supported = self.read_supported()
        mon = self.monitor_status()
        self.diesel = mon["diesel"] if mon else None
        # check multi-PID requests (much faster) work with this adapter/vehicle
        test = [p for p in (0x0C, 0x0D, 0x05) if p in self.supported]
        if not self.is_can:
            self.multi_pid = False  # J1850 vehicles answer one sensor per request
        elif len(test) > 1:
            try:
                got = self._read_batch(test)
                self.multi_pid = len(got) == len(test)
            except Exception:
                self.multi_pid = False
        self.log(f"Multi-PID fast polling: {'on' if self.multi_pid else 'off'}")
        return True

    def close(self):
        self.t.close()

    @staticmethod
    def _lines(raw, sent):
        out = []
        for line in raw.replace("\n", "\r").split("\r"):
            line = line.strip()
            if line and line.replace(" ", "").upper() != sent.replace(" ", "").upper():
                out.append(line)
        return out

    def query(self, c, timeout=5.0):
        """Send an OBD request; returns {module_id: payload bytes starting with the response SID}."""
        raw = self.cmd(c, timeout)
        lines = [l.replace(" ", "").upper() for l in self._lines(raw, c)]
        hexlines = [l for l in lines if re.fullmatch(r"[0-9A-F]+", l)]
        out = {}
        if not hexlines:
            return out
        if self.is_can and self.headers:
            hlen = 8 if "29" in (self.protocol or "") else 3
            partial = {}
            for l in hexlines:
                hdr, data = l[:hlen], l[hlen:]
                if len(data) % 2 or not data:
                    continue
                d = bytes.fromhex(data)
                pci = d[0] >> 4
                if pci == 0:
                    out[hdr] = d[1:1 + (d[0] & 0xF)]
                elif pci == 1 and len(d) >= 2:
                    partial[hdr] = [((d[0] & 0xF) << 8) | d[1], bytearray(d[2:])]
                elif pci == 2 and hdr in partial:
                    partial[hdr][1] += d[1:]
            for hdr, (length, buf) in partial.items():
                out[hdr] = bytes(buf[:length])
        else:
            data = bytearray()
            for i, l in enumerate(hexlines):
                l = re.sub(r"^[0-9A-F]:", "", l)
                if len(l) % 2:
                    continue
                d = bytes.fromhex(l)
                data += d if i == 0 else d[1:]
            out["ECU"] = bytes(data)
        return {k: v for k, v in out.items() if v and v[0] != 0x7F}

    def query_multi(self, c, timeout=5.0):
        """Like query but keeps every response frame-set per module (mode 09 can repeat)."""
        return self.query(c, timeout)

    # ---- data ----
    def read_supported(self):
        sup, base = set(), 0x00
        while base <= 0xA0:
            resp = self.query(f"01{base:02X}")
            payload = next((p for p in resp.values() if len(p) >= 6 and p[0] == 0x41), None)
            if not payload:
                break
            mask = int.from_bytes(payload[2:6], "big")
            for i in range(32):
                if mask & (1 << (31 - i)):
                    sup.add(base + i + 1)
            if not (mask & 1):
                break
            base += 0x20
        return sup

    def _decode(self, pid, data):
        try:
            return PIDS[pid][3](data)
        except Exception:
            return None

    def _read_batch(self, pids):
        resp = self.query("01" + "".join(f"{p:02X}" for p in pids))
        vals = {}
        # When several modules answer (PCM 7E8, TCM 7E9...), use the engine computer's
        # value: sort so the PCM comes first and never let a later module overwrite it.
        for _hdr, p in sorted(resp.items()):
            if not p or p[0] != 0x41:
                continue
            i = 1
            while i < len(p):
                pid = p[i]
                if pid not in PIDS:
                    break
                n = PIDS[pid][2]
                if vals.get(pid) is None:
                    vals[pid] = self._decode(pid, p[i + 1:i + 1 + n])
                i += 1 + n
        return vals

    def read_pids(self, pids):
        """Read many PIDs; batches 6 per request on CAN when supported (much faster)."""
        pids = [p for p in pids if p in PIDS]
        vals = {}
        if self.multi_pid and self.is_can:
            for i in range(0, len(pids), 6):
                vals.update(self._read_batch(pids[i:i + 6]))
        else:
            for p in pids:
                vals.update(self._read_batch([p]))
        return vals

    def read_pid(self, pid):
        return self.read_pids([pid]).get(pid)

    def read_freeze_frame(self):
        frame = {}
        for p in self.query("020200").values():
            if len(p) >= 5 and p[0] == 0x42 and (p[3] or p[4]):
                frame["Trigger DTC"] = decode_dtc(p[3], p[4])
        if not frame:
            return frame
        for pid in (0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0B, 0x0C, 0x0D, 0x0F, 0x11):
            if pid not in self.supported:
                continue
            for p in self.query(f"02{pid:02X}00").values():
                if len(p) >= 4 and p[0] == 0x42 and p[1] == pid:
                    v = self._decode(pid, p[3:])
                    if v is not None:
                        frame[pid] = v
        return frame

    def read_dtcs(self, mode="03"):
        sid = int(mode, 16) + 0x40
        codes = []
        for hdr, p in self.query(mode, timeout=8).items():
            if not p or p[0] != sid:
                continue
            body = p[2:] if self.is_can else p[1:]
            for i in range(0, len(body) - 1, 2):
                if body[i] or body[i + 1]:
                    codes.append((decode_dtc(body[i], body[i + 1]), MODULE_NAMES.get(hdr, f"Module {hdr}")))
        return list(dict.fromkeys(codes))

    def clear_dtcs(self):
        return any(p and p[0] == 0x44 for p in self.query("04", timeout=8).values())

    def read_vin(self):
        for p in self.query("0902", timeout=8).values():
            if len(p) > 3 and p[0] == 0x49:
                txt = "".join(chr(b) for b in p[3:] if 32 < b < 127)
                if len(txt) >= 17:
                    return txt[-17:]
        return None

    def read_module_info(self):
        """Read-only standard OBD info per module: ECU name, calibration IDs, CVNs."""
        mods = {}

        def name(hdr):
            return MODULE_NAMES.get(hdr, f"Module {hdr}")
        for hdr, p in self.query("090A", timeout=6).items():
            if len(p) > 3 and p[1] == 0x0A:
                mods.setdefault(name(hdr), {})["ECU name"] = bytes(p[3:]).replace(b"\0", b"").decode("ascii", "ignore").strip()
        for hdr, p in self.query("0904", timeout=6).items():
            if len(p) > 3 and p[1] == 0x04:
                body = p[3:] if self.is_can else p[2:]
                cals = [bytes(body[i:i + 16]).replace(b"\0", b"").decode("ascii", "ignore").strip()
                        for i in range(0, len(body), 16)]
                mods.setdefault(name(hdr), {})["Calibration ID"] = ", ".join(c for c in cals if c)
        for hdr, p in self.query("0906", timeout=6).items():
            if len(p) > 3 and p[1] == 0x06:
                body = p[3:] if self.is_can else p[2:]
                mods.setdefault(name(hdr), {})["CVN"] = ", ".join(body[i:i + 4].hex().upper()
                                                                  for i in range(0, len(body) - 3, 4))
        return mods

    def battery_voltage(self):
        m = re.search(r"(\d+(\.\d+)?)\s*V", self.cmd("ATRV"))
        return float(m.group(1)) if m else None

    def monitor_status(self):
        for p in self.query("0101").values():
            if len(p) >= 6 and p[0] == 0x41 and p[1] == 0x01:
                a, b, c, d = p[2:6]
                diesel = bool(b & 0x08)
                names = MONITORS_DIESEL if diesel else MONITORS_SPARK
                mons = {}
                for i, n in enumerate(["Misfire", "Fuel system", "Components"]):
                    if b & (1 << i):
                        mons[n] = not (b & (1 << (i + 4)))
                for i, n in enumerate(names):
                    if n != "-" and c & (1 << i):
                        mons[n] = not (d & (1 << i))
                return {"mil": bool(a & 0x80), "dtc_count": a & 0x7F, "diesel": diesel, "monitors": mons}
        return None
