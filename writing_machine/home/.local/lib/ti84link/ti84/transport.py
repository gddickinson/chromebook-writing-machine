"""DUSB ("DirectLink") transport: raw packets, acks and virtual packets."""
import struct
import time

import usb.core
import usb.util

try:                                   # the MacBook uses the libusb-package wheel; Debian has libusb system-wide
    import libusb_package
    _find = libusb_package.find
except ImportError:
    _find = usb.core.find

VID, PID = 0x0451, 0xE003
BUF_REQ, BUF_ALLOC, DATA_MORE, DATA_LAST, ACK = 1, 2, 3, 4, 5
V_DELAY, V_ERROR = 0xBB00, 0xEE00


class CalcBusy(Exception):
    """A key was delivered but not acknowledged: the calculator went off to compute (e.g. ENTER at a program's prompt).
    Not a failure: reconnect once it waits again."""


class CalcError(RuntimeError):
    """The calculator refused a request or the link lost sync."""


class Transport:
    def __init__(self, timeout_ms=5000, reset=True):
        self.timeout = timeout_ms
        self.dev = _find(idVendor=VID, idProduct=PID)
        if self.dev is None:
            raise CalcError("TI-84 Plus not found on USB (is it on and plugged in?)")
        if reset:  # a previous session can leave the link stalled; a port reset clears it (use sparingly)
            self.dev.reset()
            for _ in range(12):                                # it comes back after 2-5 s
                time.sleep(0.5 if _ else 2)
                self.dev = _find(idVendor=VID, idProduct=PID)
                if self.dev is not None:
                    break
            if self.dev is None:
                raise CalcError("TI-84 Plus did not come back after USB reset")
        try:
            self.dev.get_active_configuration()
        except usb.core.USBError:
            self.dev.set_configuration()
        intf = self.dev.get_active_configuration()[(0, 0)]
        usb.util.claim_interface(self.dev, intf.bInterfaceNumber)
        self.intf = intf

        def endpoint(direction):
            return usb.util.find_descriptor(intf, custom_match=lambda e: (
                usb.util.endpoint_direction(e.bEndpointAddress) == direction
                and usb.util.endpoint_type(e.bmAttributes) == usb.util.ENDPOINT_TYPE_BULK))
        self.ep_in = endpoint(usb.util.ENDPOINT_IN)
        self.ep_out = endpoint(usb.util.ENDPOINT_OUT)
        self.rx = bytearray()
        self.max_data = 250

    def close(self):
        usb.util.release_interface(self.dev, self.intf.bInterfaceNumber)
        usb.util.dispose_resources(self.dev)

    # --- raw packets: u32 size, u8 type, data ---
    def _write(self, ptype, data):
        self.ep_out.write(struct.pack(">IB", len(data), ptype) + data, self.timeout)

    def _take(self, n):
        while len(self.rx) < n:
            self.rx += self.ep_in.read(self.ep_in.wMaxPacketSize, self.timeout)
        out, self.rx = bytes(self.rx[:n]), self.rx[n:]
        return out

    def _read(self):
        """Next raw packet, answering buffer-size requests on the way."""
        while True:
            size, ptype = struct.unpack(">IB", self._take(5))
            if size > 4096 or not 1 <= ptype <= 5:
                raise CalcError(f"link out of sync (size={size}, type={ptype})")
            data = self._take(size)
            if ptype != BUF_REQ:
                return ptype, data
            self._write(BUF_ALLOC, data)

    def negotiate(self):
        self._write(BUF_REQ, struct.pack(">I", 1024))
        for _ in range(4):                                     # skip leftovers from the last session
            ptype, data = self._read()
            if ptype == BUF_ALLOC:
                break
        if ptype != BUF_ALLOC:
            raise CalcError(f"expected buffer allocation, got type {ptype}")
        self.max_data = min(struct.unpack(">I", data)[0], 1018)

    # --- virtual packets: u32 size, u16 type, data ---
    def send(self, vtype, data=b""):
        time.sleep(0.06)  # the calculator stalls if a command chases our last ack
        blob = struct.pack(">IH", len(data), vtype) + data
        for i in range(0, len(blob), self.max_data):
            last = i + self.max_data >= len(blob)
            self._write(DATA_LAST if last else DATA_MORE, blob[i:i + self.max_data])
            ptype, part = self._read()
            if ptype in (DATA_MORE, DATA_LAST):  # the calculator interrupts: usually an error
                self._write(ACK, b"\xe0\x00")
                vt = struct.unpack(">H", part[4:6])[0] if len(part) >= 6 else 0
                raise CalcError(f"calculator replied 0x{vt:04x} {part[6:].hex()} mid-send")
            if ptype != ACK:
                raise CalcError(f"expected ack, got type {ptype}")

    def recv(self, *expected):
        while True:
            blob, ptype = b"", DATA_MORE
            while ptype != DATA_LAST:
                ptype, part = self._read()
                if ptype not in (DATA_MORE, DATA_LAST):
                    raise CalcError(f"expected data, got type {ptype}")
                blob += part
                self._write(ACK, b"\xe0\x00")
            size, vtype = struct.unpack(">IH", blob[:6])
            if vtype == V_DELAY:
                continue  # "please wait": the real reply follows (the value is often 0xffffffff)
            if vtype == V_ERROR:
                raise CalcError(f"calculator error 0x{blob[6:].hex()}")
            if expected and vtype not in expected:
                raise CalcError(f"unexpected reply 0x{vtype:04x}: {blob[6:].hex()}")
            return vtype, blob[6:6 + size]
