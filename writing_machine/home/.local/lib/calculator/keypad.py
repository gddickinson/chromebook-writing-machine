"""Calculator keypad layout: 5 rows x 8 keys. Each key is (label, action, kind).

action: text to insert, or a command in angle brackets: <ac> clear, <del> delete one, <eq> equals,
<neg> change the sign of the last number. kind sets the colour: num, op, fn, eq, clear.
Functions insert their name and an opening bracket; the closing bracket is optional.
"""

ROWS = [
    [("sin", "sin(", "fn"), ("cos", "cos(", "fn"), ("tan", "tan(", "fn"), ("π", "π", "fn"),
     ("(", "(", "op"), (")", ")", "op"), ("Del", "<del>", "clear"), ("AC", "<ac>", "clear")],
    [("ln", "ln(", "fn"), ("log", "log(", "fn"), ("√", "√(", "fn"), ("x²", "^2", "fn"),
     ("7", "7", "num"), ("8", "8", "num"), ("9", "9", "num"), ("÷", "÷", "op")],
    [("eˣ", "e^(", "fn"), ("10ˣ", "10^(", "fn"), ("xʸ", "^", "fn"), ("1/x", "^(−1)", "fn"),
     ("4", "4", "num"), ("5", "5", "num"), ("6", "6", "num"), ("×", "×", "op")],
    [("n!", "!", "fn"), ("%", "%", "fn"), ("±", "<neg>", "fn"), ("e", "e", "fn"),
     ("1", "1", "num"), ("2", "2", "num"), ("3", "3", "num"), ("−", "−", "op")],
    [("Ans", "Ans", "fn"), ("×10ⁿ", "×10^", "fn"), ("sin⁻¹", "asin(", "fn"), ("cos⁻¹", "acos(", "fn"),
     ("0", "0", "num"), (".", ".", "num"), ("=", "<eq>", "eq"), ("+", "+", "op")],
]

# Typed characters that are shown with nicer symbols.
TYPED = {"*": "×", "/": "÷", "-": "−"}
OPERATORS = set("+−×÷^")
