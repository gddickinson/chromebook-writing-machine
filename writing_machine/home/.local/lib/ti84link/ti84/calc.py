"""High-level TI-84 Plus operations: screen, keys, list/get/send/delete variables, run a program, numbers and lists.

From the TI-84-plus project on the MacBook (claude_test/TI-84-plus), with additions for the Chromebook.
"""
import struct
import time

import usb.core

from .keys import KEYS
from .transport import CalcBusy, CalcError, Transport
from . import values as V

P_NAME, P_SCREEN = 0x02, 0x22
A_SIZE, A_TYPE, A_ARCHIVED, A_VERSION = 1, 2, 3, 8
W, H = 96, 64


class Calc:
    def __init__(self, allow_reset=True):
        self._open(allow_reset)

    def _open(self, allow_reset=True):
        """Connect: first without a port reset (gentler, and usually enough), then with one if allowed."""
        try:
            self.t = Transport(timeout_ms=2000, reset=False)
            self.t.negotiate()
            self.t.timeout = 5000
        except (CalcError, usb.core.USBError):
            try:
                self.t.close()
            except (AttributeError, usb.core.USBError):
                pass
            if not allow_reset:
                raise
            self.t = Transport()
            self.t.negotiate()
        self.t.send(0x0001, struct.pack(">5H", 3, 1, 0, 0, 0x07D0))  # normal mode
        self.t.recv(0x0012)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.t.close()

    def param(self, pid):
        """Raw bytes of one device parameter, or None if unsupported."""
        self.t.send(0x0007, struct.pack(">HH", 1, pid))
        _, d = self.t.recv(0x0008)
        if d[4]:
            return None
        return d[7:7 + struct.unpack(">H", d[5:7])[0]]

    def screen(self):
        """The 96x64 screen as a numpy array of 0/1 (1 = dark pixel)."""
        import numpy as np
        raw = self.param(P_SCREEN)
        if raw is None or len(raw) != W * H // 8:
            raise CalcError("no screenshot available")
        return np.unpackbits(np.frombuffer(raw, np.uint8)).reshape(H, W)

    @staticmethod
    def _header(d):
        """Parse a variable header into {name, size, type, archived, version}."""
        j = 1 + (d[0] + 1 if d[0] else 0)  # skip folder
        n = d[j]
        name = d[j + 1:j + 1 + n]
        j += 1 + (n + 1 if n else 0)
        count, j = struct.unpack(">H", d[j:j + 2])[0], j + 2
        attrs = {}
        for _ in range(count):
            aid, bad = struct.unpack(">HB", d[j:j + 3])
            j += 3
            if not bad:
                size = struct.unpack(">H", d[j:j + 2])[0]
                attrs[aid] = d[j + 2:j + 2 + size]
                j += 2 + size
        num = {k: int.from_bytes(v, "big") for k, v in attrs.items()}
        return dict(name=name, size=num.get(A_SIZE), type=num.get(A_TYPE, 0) & 0xFF,
                    archived=bool(num.get(A_ARCHIVED)), version=num.get(A_VERSION, 0))

    def list_vars(self):
        aids = (A_SIZE, A_TYPE, A_ARCHIVED, A_VERSION)
        self.t.send(0x0009, struct.pack(">I4H", 4, *aids) + bytes.fromhex("00010001000101"))
        out = []
        while True:
            vtype, d = self.t.recv(0x000A, 0xDD00)
            if vtype == 0xDD00:
                return out
            out.append(self._header(d))

    def key(self, *names):
        """Press keys by name, e.g. key("CLEAR", "6", "*", "7", "ENTER")."""
        for name in names:
            self.t.send(0x0011, b"\x00\x00\x03" + struct.pack(">H", KEYS[name]))
            self.t.timeout, wait = 1500, self.t.timeout       # acks come within ~0.5 s unless it is computing
            try:
                self.t.recv(0xAA00)
            except usb.core.USBTimeoutError:
                raise CalcBusy(f"{name} started the calculator working")
            finally:
                self.t.timeout = wait
            time.sleep(0.15)

    def send_var(self, name, vtype, data):
        """Write a variable to RAM. data includes its own length word. Programs are sent from the home screen:
        sending one while a program sits at a Pause knocks the calculator off USB."""
        if vtype in (5, 6):
            self.leave_program()
        n = name.encode()
        attrs = [(A_TYPE, bytes((0xF0, 0x07, 0, vtype))), (A_ARCHIVED, b"\0"),
                 (A_VERSION, bytes(4))]
        rts = bytes((0, len(n))) + n + b"\0" + struct.pack(">IBH", len(data), 1, len(attrs))
        for aid, val in attrs:
            rts += struct.pack(">HH", aid, len(val)) + val
        self.t.send(0x000B, rts)
        self.t.recv(0xAA00)
        self.t.send(0x000D, data)
        self.t.recv(0xAA00)
        self.t.send(0xDD00)

    def delete_var(self, name, vtype=5):
        n = name.encode()
        self.t.send(0x0010, bytes((0, len(n))) + n + b"\0" + struct.pack(">HHH", 1, 0x11, 4)
                    + bytes((0xF0, 0x0B, 0, vtype)) + bytes.fromhex("0100000000"))
        self.t.recv(0xAA00)

    def delete_program(self, name):
        self.delete_var(name, 5)

    def launch_program(self, menu_index):
        """Run the nth (1-9) program in the PRGM menu. Ends this session: the
        calculator stops answering USB while a program runs."""
        self.key("QUIT", "CLEAR", "PRGM", str(menu_index))
        try:
            self.t.send(0x0011, b"\x00\x00\x03" + struct.pack(">H", KEYS["ENTER"]))
        except (CalcError, usb.core.USBError):
            pass  # the program started before the ack came back

    def get_var(self, name, vtype):
        """Read a variable's data (including its own length word)."""
        n = name.encode()
        self.t.send(0x000C, bytes((0, len(n))) + n + b"\0\x01\xff\xff\xff\xff"
                    + struct.pack(">HH", 1, A_SIZE) + struct.pack(">HHH", 1, 0x11, 4)
                    + bytes((0xF0, 0x0B, 0, vtype)) + b"\0\0")
        self.t.recv(0x000A)
        return self.t.recv(0x000D)[1]

    def launch_by_name(self, name):
        """Run a program: QUIT to the home screen, PRGM, move to it, ENTER pastes prgmNAME, ENTER runs it.
        Ends this session (the calculator stops answering while the program computes)."""
        names = sorted(v["name"] for v in self.list_vars() if v["type"] in (5, 6))
        i, n = names.index(name.encode()), len(names)
        moves = ["DOWN"] * i if i <= n - i else ["UP"] * (n - i)       # the menu wraps round
        self.leave_program()
        self.key("PRGM", *moves, "ENTER")
        try:
            self.t.send(0x0011, b"\x00\x00\x03" + struct.pack(">H", KEYS["ENTER"]))
        except (CalcError, usb.core.USBError):
            pass  # the program started before the ack came back

    def leave_program(self):
        """Get back to the home screen from wherever a program left the calculator: QUIT leaves a prompt or menu
        (the calculator then restarts its USB link, so reconnect); at a Pause QUIT goes unanswered and ENTER moves
        the program on. Repeat until QUIT and CLEAR are both answered. A program busy computing can't be stopped
        over USB (only ON on the calculator does that)."""
        for _ in range(5):
            try:
                self.key("QUIT")
                time.sleep(0.4)
                self.key("CLEAR")                              # answered: we are on the home screen
                return
            except CalcBusy:                                   # QUIT is ignored at a Pause: ENTER goes on
                self._reopen()
                try:
                    self.key("ENTER")
                except (CalcError, CalcBusy, usb.core.USBError):
                    self._reopen()
            except (CalcError, usb.core.USBError):             # quitting a prompt restarts the link
                self._reopen()
        raise CalcError("the TI-84 is still busy with a program")

    def _reopen(self):
        try:
            self.t.close()
        except usb.core.USBError:
            pass
        for i in range(6):
            time.sleep(1.0 + i)
            try:
                return self._open(allow_reset=i in (2, 5))
            except (CalcError, usb.core.USBError):
                pass
        raise CalcError("the TI-84 didn't come back after leaving the program")

    # --- numbers and lists (names as the user writes them: A, THETA or theta, L1) ---
    def get_real(self, name):
        return V.decode_real(self.get_var(V.var_name(name), V.REAL))

    def set_real(self, name, x):
        self.send_var(V.var_name(name), V.REAL, V.encode_real(x))

    def get_list(self, name):
        return V.decode_list(self.get_var(V.var_name(name), V.LIST))

    def set_list(self, name, xs):
        self.send_var(V.var_name(name), V.LIST, V.encode_list(xs))
