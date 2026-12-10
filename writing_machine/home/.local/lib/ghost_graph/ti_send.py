"""Send the graph's y = f(x) lines to a plugged-in TI-84 as Y1, Y2, ... (and slider values as its letters A-Z).

plan(graph) -> (sends, skipped): sends = [(slot, ti_text, entry)], skipped = [(entry, reason)]. Only y = f(x)
lines fit the TI-84's function mode; polar, parametric, regions and data are skipped with a reason.
TISender.send(graph): runs on a thread; .state (idle | busy | done | error) and .message.
Tested on the real TI-84 Plus (OS 2.55) 2026-12-09: a function sent as type 3 to "Y₁" graphs when GRAPH is
pressed on the calculator. Pressing GRAPH over USB keeps the calculator busy and it dropped off USB, so the app
asks you to press GRAPH yourself.
"""
import threading

from data import TIReader, _plain

SLOTS = 9


def plan(graph):
    sends, skipped = [], []
    for e in graph.entries:
        if not (e.on and e.parsed) or e.error:
            continue
        if e.parsed.kind != "function":
            if e.parsed.kind != "slider":
                skipped.append((e, "the TI-84's function mode only takes y = … lines"))
            continue
        ti = e.parsed.parts[0].ti
        if ti is None:
            skipped.append((e, "uses something the TI-84 doesn't have"))
        elif e.parsed.rng:
            skipped.append((e, "has a range in { }"))
        elif len(sends) >= SLOTS:
            skipped.append((e, "only 9 Y= slots"))
        else:
            sends.append((len(sends) + 1, ti, e))
    return sends, skipped


class TISender:
    def __init__(self):
        self.state, self.message = "idle", ""

    def send(self, graph):
        if self.state == "busy":
            return
        sends, skipped = plan(graph)
        if not sends:
            self.state, self.message = "error", "Nothing to send: the TI-84 takes y = … lines"
            return
        letters = {k.upper(): v["value"] for k, v in graph.sliders.items()
                   if any(k in e.parsed.params for _, _, e in sends)}
        self.state, self.message = "busy", "Sending to the TI-84…"
        threading.Thread(target=self._send, args=(sends, skipped, letters), daemon=True).start()

    def _send(self, sends, skipped, letters):
        try:
            Calc, V = TIReader._driver()
            from ti84.basic import compile_basic
            with Calc() as c:
                for slot, ti, _ in sends:
                    c.send_var("Y" + chr(0x2080 + slot), V.EQU, compile_basic(ti))
                for name, value in letters.items():
                    c.set_real(name, value)
            msg = f"Sent Y1–Y{len(sends)}" if len(sends) > 1 else "Sent Y1"
            if letters:
                msg += " and " + ", ".join(f"{k} = {v:g}" for k, v in letters.items())
            msg += ". Press GRAPH on the TI-84."
            if skipped:
                msg += f" ({len(skipped)} line{'s' if len(skipped) > 1 else ''} not sent: {skipped[0][1]})"
            self.state, self.message = "done", msg
        except Exception as e:                            # noqa: BLE001
            self.state, self.message = "error", _plain(e)
