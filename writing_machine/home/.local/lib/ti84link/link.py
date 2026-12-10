"""Link: one background thread that owns the USB connection to the TI-84, so the screen never freezes.

The UI queues jobs, link.do(fn, done), where fn(calc) runs on the thread and done(result, error) is called back on
the UI thread from link.poll(). While nothing is queued and link.mirror is True, it reads the calculator's screen
about three times a second (link.screen, a 64x96 numpy array of 0/1).

link.state is one of: "unplugged", "connecting", "ready", "busy" (connected but not answering: a program is
computing, or the calculator is off). link.run_program() sends nothing itself; it presses the keys that run a
program, after which the calculator stops answering until the program waits for input or ends.
"""
import queue
import threading
import time

import usb.core

from ti84 import transport
from ti84.calc import Calc
from ti84.transport import CalcBusy, CalcError

FRAME_GAP = 0.25


def plugged_in():
    try:
        return transport._find(idVendor=transport.VID, idProduct=transport.PID) is not None
    except usb.core.NoBackendError:
        return False


class Link(threading.Thread):
    def __init__(self, fake=None):
        super().__init__(daemon=True)
        self.jobs, self.done = queue.Queue(), queue.Queue()
        self.calc, self.fake = fake, fake
        self.state = "ready" if fake else "unplugged"
        self.screen, self.screen_time = None, 0.0
        self.mirror, self.stopping = True, False
        self.error_at, self.message, self.fails = 0.0, "", 0
        self.restart_until = 0.0                     # the calculator restarts its USB when a program starts

    # --- used by the UI thread ---------------------------------------------------------------------------
    def do(self, fn, done=None):
        self.jobs.put((fn, done))

    def keys(self, *names, done=None):
        self.do(lambda c: c.key(*names), done)

    def run_program(self, name, done=None):
        def job(c):
            c.launch_by_name(name)
            self.restart_until = time.time() + 20
            self._drop(pause=1.5)
        self.do(job, done)

    def poll(self):
        """Call each frame: runs finished jobs' callbacks here, on the UI thread."""
        while True:
            try:
                done, result, error = self.done.get_nowait()
            except queue.Empty:
                return
            if done:
                done(result, error)

    def pending(self):
        return self.jobs.qsize()

    def stop(self):
        self.stopping = True

    # --- the thread ------------------------------------------------------------------------------------
    def _drop(self, pause=0.0):
        if self.calc and not self.fake:
            try:
                self.calc.t.close()
            except (usb.core.USBError, AttributeError):
                pass
            self.calc = None
        time.sleep(pause)

    def _connect(self):
        if self.calc:
            return True
        if not plugged_in():
            if time.time() < self.restart_until:     # gone for a moment while the program starts
                self.state = "busy"
                return False
            self.state = "unplugged"
            return False
        self.state = "connecting"
        try:
            # a port reset clears a stalled link, but resetting a busy calculator over and over upsets its USB:
            # reset only on every third try
            self.calc = Calc(allow_reset=self.fails % 3 == 2)
            self.state, self.fails, self.message = "ready", 0, ""
            return True
        except (CalcError, usb.core.USBError) as err:
            self.state, self.message, self.fails = "busy", str(err), self.fails + 1
            self._drop()
            return False

    def run(self):
        while not self.stopping:
            if not self._connect():
                time.sleep(1.0 if self.state == "unplugged" else min(1.0 + self.fails, 5.0))
                if self.state == "unplugged":
                    self._fail_queued("The TI-84 isn't plugged in.")
                continue
            try:
                fn, done = self.jobs.get(timeout=0.05)
            except queue.Empty:
                fn = done = None
            try:
                if fn:
                    result = fn(self.calc)
                    self.done.put((done, result, None))
                    if self.calc and self.mirror:
                        self.screen_time = 0.0               # show what the job changed straight away
                elif self.mirror and time.time() - self.screen_time > FRAME_GAP:
                    self.screen = self.calc.screen()
                    self.screen_time = time.time()
                self.state = "ready"
            except CalcBusy:                                 # the keys went in; it is computing
                if fn:
                    self.done.put((done, None, None))
                self.state, self.message = "busy", "working"
                self._drop(pause=0.5)
            except (CalcError, usb.core.USBError, OSError) as err:
                if fn:
                    self.done.put((done, None, friendly(err)))
                self.state, self.message = "busy", str(err)
                self._drop(pause=1.0)
            except Exception as err:                         # a bug in a job: report it, keep the link
                if fn:
                    self.done.put((done, None, f"{type(err).__name__}: {err}"))
        self._drop()

    def _fail_queued(self, why):
        while True:
            try:
                _, done = self.jobs.get_nowait()
            except queue.Empty:
                return
            self.done.put((done, None, why))


def friendly(err):
    text = str(err)
    if "0x" in text and "error" in text:
        return "The TI-84 said no (is that name in use, or its memory full?)"
    if "timed out" in text.lower() or "Errno 110" in text:
        return "The TI-84 didn't answer: it may be running a program. Try again when it's waiting."
    return "Lost the link to the TI-84: " + text
