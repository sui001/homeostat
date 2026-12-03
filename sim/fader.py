"""The motorised fader that plays unit TL: a USB-serial bridge for the editor.

A background thread finds the fader (an ESP32-S3 SuperMini: Espressif's USB id 303A, or the port
in FADER_PORT), reads its status lines and keeps the latest, and passes on where TL should be.
It lets go when the port vanishes (unplugged, or being flashed) and picks it up again after.

An Espressif port is only kept if it shows itself as the fader (its {"deg":...} line, 25 a second)
within FADER_SAY_AFTER seconds. Anything else (an S3 pot node, a blank board, one being flashed) is
let go and left alone until it is unplugged, so the editor never sits on a port it doesn't own
(3 Dec 2026: it held a new SuperMini node's port and blocked flashing). FADER_PORT skips the test.
The sim and the /fader page talk to it through the editor's /api/fader.

    python fader.py            print what the fader says, for a quick look
"""
import json, os, threading, time

try:
    import serial
    from serial.tools import list_ports
except ImportError:                  # armster may not have pyserial: the editor still runs
    serial = None

ESPRESSIF_VID = 0x303A
_lock = threading.Lock()
_state = dict(connected=False, port=None, version=None, deg=None, pos=None, tgt=None, mode=None,
              at=0.0, note=None, notes=[], error=None if serial else "pyserial is not installed here")
_out = []                            # lines to send
_not_fader = set()                   # Espressif ports that didn't show themselves as the fader, till unplugged
FADER_SAY_AFTER = 3.0                # s: an Espressif port with no fader line by then is let go
_started = [False]


def find_port():
    if os.environ.get("FADER_PORT"):
        return os.environ["FADER_PORT"]
    try:                             # an S3 SuperMini pot node (node_v1.22+) has the same USB id: skip nodes
        from node import is_node_port
    except ImportError:
        from .node import is_node_port
    present = [p.device for p in list_ports.comports() if p.vid == ESPRESSIF_VID]
    _not_fader.intersection_update(present)                   # unplugged: ask again next time
    ports = [p for p in present if p not in _not_fader and not is_node_port(p)]
    return ports[0] if len(ports) == 1 else None


def _is_fader_line(text):
    """The fader's status line: {"deg":..,"pos":..} with no unit ("u") or ring, which a node's have."""
    if text.startswith("homeostat_fader"):
        return True
    if not text.startswith('{"deg"'):
        return False
    try:
        d = json.loads(text)
    except ValueError:
        return False
    return "deg" in d and "u" not in d and "ring" not in d


def _run():
    while True:
        port = find_port()
        if not port:
            with _lock:
                _state.update(connected=False, port=None, error="no fader found (plug it in, or set FADER_PORT)")
            time.sleep(2); continue
        trusted = bool(os.environ.get("FADER_PORT"))     # named by hand: no need to show itself
        try:
            s = serial.Serial()
            s.port, s.baudrate, s.timeout = port, 115200, 0.2
            s.dtr = False; s.rts = False     # opening must not reset or hold an S3 (its USB serial reads these)
            s.open()
            with s:
                s.write(b"V\n")
                buf = b""
                opened, shown = time.time(), trusted
                while True:
                    if not shown and time.time() - opened > FADER_SAY_AFTER:
                        _not_fader.add(port)  # a node, a blank board, one being flashed: not ours
                        raise IOError("%s didn't show itself as the fader in %.0f s: left alone until unplugged"
                                      % (port, FADER_SAY_AFTER))
                    with _lock:
                        out, _out[:] = list(_out), []
                    for line in (out if shown else []):   # nothing is sent to a port that may not be the fader
                        s.write((line + "\n").encode())
                    buf += s.read(s.in_waiting or 1)
                    while b"\n" in buf:
                        raw, buf = buf.split(b"\n", 1)
                        text = raw.decode(errors="replace").strip()
                        if text.startswith("node_v") or text.startswith('{"version":"node_v'):
                            _not_fader.add(port)      # a SuperMini pot node: node.py's, not ours
                            raise IOError("%s is a pot node, not the fader" % port)
                        if not shown and _is_fader_line(text):
                            shown = True
                            with _lock:
                                _state.update(connected=True, port=port, error=None)
                        if shown:
                            _take(text)
        except Exception as e:           # unplugged, flashed, busy, or not the fader: try again shortly
            with _lock:
                _state.update(connected=False, error="lost the fader on %s: %s" % (port, e))
            time.sleep(1)


def _take(line):
    if not line:
        return
    if line.startswith("{"):
        try:
            d = json.loads(line)
        except ValueError:
            return
        with _lock:
            if "version" in d:
                _state["version"] = d["version"]
            else:
                _state.update(d, at=time.time())
        return
    with _lock:
        _state["note"] = line            # "hand on: letting go", "FAULT: ...", boot line, tuning echo
        _state["notes"] = (_state["notes"] + [time.strftime("%H:%M:%S ") + line])[-12:]


def start():
    if serial and not _started[0]:
        _started[0] = True
        threading.Thread(target=_run, daemon=True).start()


DRIVER_STALE = 1.5                   # s: a driving page that has gone quiet this long gives the fader up
_driver = dict(id=None, at=0.0)


def follow(deg, who=None, claim=False):
    """Ask the fader to follow TL at this deflection (degrees, -50..+50), for the page `who`.
    One page drives at a time, as each page runs its own homeostat: the page that last claimed it
    (ticked its box), or any page once the driver has gone quiet. deg None just keeps the claim
    alive (a page whose TL is being held by the hand at the fader). True if `who` is the driver."""
    now = time.time()
    with _lock:
        if not (claim or _driver["id"] is None or who == _driver["id"] or now - _driver["at"] > DRIVER_STALE):
            return False
        _driver.update(id=who, at=now)
        if deg is not None:
            deg = max(-50.0, min(50.0, float(deg)))
            _out[:] = [l for l in _out if not l.startswith("T ")] + ["T %.2f" % deg]   # only the newest matters
        return True


def state():
    with _lock:
        s = dict(_state, notes=list(_state["notes"]))
        s["driver"] = _driver["id"]
        s["driver_age"] = round(time.time() - _driver["at"], 2) if _driver["at"] else None
    s["age"] = round(time.time() - s["at"], 2) if s["at"] else None
    if s["connected"] and s["age"] is not None and s["age"] > 1.0:
        s["error"] = "the fader has gone quiet"
    return s


if __name__ == "__main__":
    start()
    while True:
        print(state()); time.sleep(0.5)
