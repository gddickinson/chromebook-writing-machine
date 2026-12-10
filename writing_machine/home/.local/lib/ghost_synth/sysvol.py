"""System volume (the speakers' Master control, the same one the keyboard's volume keys change).

get() -> (percent, muted); change(step) raises/lowers by step percent and unmutes; toggle_mute().
Uses amixer on the PCH card by name (the card numbers swap between boots).
"""
import re, subprocess

CARD = "PCH"


def _amixer(*args):
    return subprocess.run(["amixer", "-c", CARD] + list(args), capture_output=True, text=True, timeout=2).stdout


def get():
    m = re.search(r"\[(\d+)%\].*\[(on|off)\]", _amixer("sget", "Master"))
    return (int(m.group(1)), m.group(2) == "off") if m else (None, False)


def change(step):
    _amixer("-q", "sset", "Master", f"{abs(step)}%{'+' if step > 0 else '-'}", "unmute")
    for ctl in ("Speaker", "Headphone"):
        _amixer("-q", "sset", ctl, "unmute")


def toggle_mute():
    _amixer("-q", "sset", "Master", "toggle")
