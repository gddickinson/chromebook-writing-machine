"""The TI-84 Plus keypad for the on-screen remote.

Each key: (label, key name, 2nd label, 2nd key name, alpha label, alpha key name); key names are ti84/keys.py
names, None where a remote press can't do it. Rows are laid out 5 across, like the calculator.
"""
ROWS = [
    [("Y=", "Y=", "STAT PLOT", "STATPLOT", "", None), ("WINDOW", "WINDOW", "TBLSET", "TBLSET", "", None),
     ("ZOOM", "ZOOM", "FORMAT", "FORMAT", "", None), ("TRACE", "TRACE", "CALC", "CALC", "", None),
     ("GRAPH", "GRAPH", "TABLE", "TABLE", "", None)],
    [("2nd", "<2nd>", "", None, "", None), ("MODE", "MODE", "QUIT", "QUIT", "", None),
     ("DEL", "DEL", "INS", "INS", "", None), ("◀", "LEFT", "", None, "", None), ("▶", "RIGHT", "", None, "", None)],
    [("ALPHA", "<alpha>", "", None, "", None), ("X,T,θ,n", "X", "LINK", "LINK", "", None),
     ("STAT", "STAT", "LIST", "LIST", "", None), ("▲", "UP", "", None, "", None), ("▼", "DOWN", "", None, "", None)],
    [("MATH", "MATH", "TEST", "TEST", "A", "ALPHA-A"), ("APPS", "APPS", "ANGLE", "ANGLE", "B", "ALPHA-B"),
     ("PRGM", "PRGM", "DRAW", "DRAW", "C", "ALPHA-C"), ("VARS", "VARS", "DISTR", "DISTR", "", None),
     ("CLEAR", "CLEAR", "", None, "", None)],
    [("x⁻¹", "x^-1", "MATRIX", "MATRIX", "D", "ALPHA-D"), ("SIN", "SIN", "SIN⁻¹", "SIN^-1", "E", "ALPHA-E"),
     ("COS", "COS", "COS⁻¹", "COS^-1", "F", "ALPHA-F"), ("TAN", "TAN", "TAN⁻¹", "TAN^-1", "G", "ALPHA-G"),
     ("^", "^", "π", "PI", "H", "ALPHA-H")],
    [("x²", "x^2", "√", "SQRT", "I", "ALPHA-I"), (",", ",", "EE", "EE", "J", "ALPHA-J"),
     ("(", "(", "{", "{", "K", "ALPHA-K"), (")", ")", "}", "}", "L", "ALPHA-L"), ("÷", "/", "", None, "M", "ALPHA-M")],
    [("LOG", "LOG", "10ˣ", "10^x", "N", "ALPHA-N"), ("7", "7", "", None, "O", "ALPHA-O"),
     ("8", "8", "", None, "P", "ALPHA-P"), ("9", "9", "", None, "Q", "ALPHA-Q"), ("×", "*", "[", "[", "R", "ALPHA-R")],
    [("LN", "LN", "eˣ", "e^x", "S", "ALPHA-S"), ("4", "4", "", None, "T", "ALPHA-T"),
     ("5", "5", "", None, "U", "ALPHA-U"), ("6", "6", "", None, "V", "ALPHA-V"), ("−", "-", "]", "]", "W", "ALPHA-W")],
    [("STO→", "STO", "RCL", "RCL", "X", "ALPHA-X"), ("1", "1", "", None, "Y", "ALPHA-Y"),
     ("2", "2", "", None, "Z", "ALPHA-Z"), ("3", "3", "", None, "θ", "THETA"), ("+", "+", "MEM", "MEM", '"', '"')],
    [("ON", None, "", None, "", None), ("0", "0", "CATALOG", "CATALOG", "␣", " "),
     (".", ".", "i", "i", ":", ":"), ("(−)", "(-)", "ANS", "ANS", "?", None),
     ("ENTER", "ENTER", "ENTRY", "ENTRY", "", None)],
]

# Chromebook keyboard -> calculator key, for typing straight into the calculator.
TYPED = {"+": "+", "-": "-", "*": "*", "/": "/", "^": "^", "(": "(", ")": ")", ",": ",", ".": ".", "~": "(-)",
         '"': '"', ":": ":", "{": "{", "}": "}", "[": "[", "]": "]", " ": " ", ">": "STO"}
TYPED.update({str(i): str(i) for i in range(10)})
TYPED.update({c: f"ALPHA-{c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"})
TYPED.update({c.lower(): f"ALPHA-{c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"})
