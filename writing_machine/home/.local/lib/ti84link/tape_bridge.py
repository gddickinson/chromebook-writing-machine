"""Put a number on the Chromebook calculator's tape (~/.local/lib/calculator/history.py's file), so it can be
tapped and used there. Only TI-84 Link and the calculator write the tape, and they never run at the same time."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calculator"))
import history  # noqa: E402

from ti84.values import fmt  # noqa: E402


def add(label, value):
    history.add(history.load(), label, value, fmt(value))
