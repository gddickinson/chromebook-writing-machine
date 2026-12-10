"""TI-83 Plus / TI-84 Plus BASIC tokens as typeable text (the spellings used in the editor and in .bas files).

Conventions: -> store, != <= >= comparisons, sqrt( pi theta, ^2 ^3 ^-1, |E for the "times ten to the", ~ for a
negative sign (the editor also turns a "-" at the start of an expression into it), [A]..[J] matrices, L1..L6 lists,
Y1..Y0 functions, Str1..Str0, Pic1..Pic0. Commands that take a space keep it ("Disp ", "If ", "Input ").
"""
ONE_BYTE = {
    0x01: ">DMS", 0x02: ">Dec", 0x03: ">Frac", 0x04: "->", 0x05: "Boxplot", 0x06: "[", 0x07: "]", 0x08: "{",
    0x09: "}", 0x0A: "^r", 0x0B: "^o", 0x0C: "^-1", 0x0D: "^2", 0x0E: "^T", 0x0F: "^3", 0x10: "(", 0x11: ")",
    0x12: "round(", 0x13: "pxl-Test(", 0x14: "augment(", 0x15: "rowSwap(", 0x16: "row+(", 0x17: "*row(",
    0x18: "*row+(", 0x19: "max(", 0x1A: "min(", 0x1B: "R>Pr(", 0x1C: "R>Ptheta(", 0x1D: "P>Rx(", 0x1E: "P>Ry(",
    0x1F: "median(", 0x20: "randM(", 0x21: "mean(", 0x22: "solve(", 0x23: "seq(", 0x24: "fnInt(", 0x25: "nDeriv(",
    0x27: "fMin(", 0x28: "fMax(", 0x29: " ", 0x2A: '"', 0x2B: ",", 0x2C: "[i]", 0x2D: "!", 0x2E: "CubicReg ",
    0x2F: "QuartReg ", 0x3A: ".", 0x3B: "|E", 0x3C: " or ", 0x3D: " xor ", 0x3E: ":", 0x3F: "\n", 0x40: " and ",
    0x5B: "theta", 0x5F: "prgm", 0x64: "Radian", 0x65: "Degree", 0x66: "Normal", 0x67: "Sci", 0x68: "Eng",
    0x69: "Float", 0x6A: "=", 0x6B: "<", 0x6C: ">", 0x6D: "<=", 0x6E: ">=", 0x6F: "!=", 0x70: "+", 0x71: "-",
    0x72: "Ans", 0x73: "Fix ", 0x74: "Horiz", 0x75: "Full", 0x76: "Func", 0x77: "Param", 0x78: "Polar", 0x79: "Seq",
    0x7A: "IndpntAuto", 0x7B: "IndpntAsk", 0x7C: "DependAuto", 0x7D: "DependAsk", 0x7F: "[square]", 0x80: "[plus]",
    0x81: "[dot]", 0x82: "*", 0x83: "/", 0x84: "Trace", 0x85: "ClrDraw", 0x86: "ZStandard", 0x87: "ZTrig",
    0x88: "ZBox", 0x89: "Zoom In", 0x8A: "Zoom Out", 0x8B: "ZSquare", 0x8C: "ZInteger", 0x8D: "ZPrevious",
    0x8E: "ZDecimal", 0x8F: "ZoomStat", 0x90: "ZoomRcl", 0x91: "PrintScreen", 0x92: "ZoomSto", 0x93: "Text(",
    0x94: " nPr ", 0x95: " nCr ", 0x96: "FnOn ", 0x97: "FnOff ", 0x98: "StorePic ", 0x99: "RecallPic ",
    0x9A: "StoreGDB ", 0x9B: "RecallGDB ", 0x9C: "Line(", 0x9D: "Vertical ", 0x9E: "Pt-On(", 0x9F: "Pt-Off(",
    0xA0: "Pt-Change(", 0xA1: "Pxl-On(", 0xA2: "Pxl-Off(", 0xA3: "Pxl-Change(", 0xA4: "Shade(", 0xA5: "Circle(",
    0xA6: "Horizontal ", 0xA7: "Tangent(", 0xA8: "DrawInv ", 0xA9: "DrawF ", 0xAB: "rand", 0xAC: "pi",
    0xAD: "getKey", 0xAE: "'", 0xAF: "?", 0xB0: "~", 0xB1: "int(", 0xB2: "abs(", 0xB3: "det(", 0xB4: "identity(",
    0xB5: "dim(", 0xB6: "sum(", 0xB7: "prod(", 0xB8: "not(", 0xB9: "iPart(", 0xBA: "fPart(", 0xBC: "sqrt(",
    0xBD: "cuberoot(", 0xBE: "ln(", 0xBF: "e^(", 0xC0: "log(", 0xC1: "10^(", 0xC2: "sin(", 0xC3: "sin^-1(",
    0xC4: "cos(", 0xC5: "cos^-1(", 0xC6: "tan(", 0xC7: "tan^-1(", 0xC8: "sinh(", 0xC9: "sinh^-1(", 0xCA: "cosh(",
    0xCB: "cosh^-1(", 0xCC: "tanh(", 0xCD: "tanh^-1(", 0xCE: "If ", 0xCF: "Then", 0xD0: "Else", 0xD1: "While ",
    0xD2: "Repeat ", 0xD3: "For(", 0xD4: "End", 0xD5: "Return", 0xD6: "Lbl ", 0xD7: "Goto ", 0xD8: "Pause ",
    0xD9: "Stop", 0xDA: "IS>(", 0xDB: "DS<(", 0xDC: "Input ", 0xDD: "Prompt ", 0xDE: "Disp ", 0xDF: "DispGraph",
    0xE0: "Output(", 0xE1: "ClrHome", 0xE2: "Fill(", 0xE3: "SortA(", 0xE4: "SortD(", 0xE5: "DispTable",
    0xE6: "Menu(", 0xE7: "Send(", 0xE8: "Get(", 0xE9: "PlotsOn ", 0xEA: "PlotsOff ", 0xEB: "|L", 0xEC: "Plot1(",
    0xED: "Plot2(", 0xEE: "Plot3(", 0xF0: "^", 0xF1: "xroot", 0xF2: "1-Var Stats ", 0xF3: "2-Var Stats ",
    0xF4: "LinReg(a+bx) ", 0xF5: "ExpReg ", 0xF6: "LnReg ", 0xF7: "PwrReg ", 0xF8: "Med-Med ", 0xF9: "QuadReg ",
    0xFA: "ClrList ", 0xFB: "ClrTable", 0xFC: "Histogram", 0xFD: "xyLine", 0xFE: "Scatter", 0xFF: "LinReg(ax+b) ",
}
ONE_BYTE.update({0x30 + i: str(i) for i in range(10)})
ONE_BYTE.update({0x41 + i: chr(65 + i) for i in range(26)})

TWO_BYTE = {}
TWO_BYTE.update({0x5C00 + i: f"[{chr(65 + i)}]" for i in range(10)})                  # matrices
TWO_BYTE.update({0x5D00 + i: f"L{i + 1}" for i in range(6)})                            # lists
TWO_BYTE.update({0x5E10 + i: f"Y{(i + 1) % 10}" for i in range(10)})                    # functions
TWO_BYTE.update({0x6000 + i: f"Pic{(i + 1) % 10}" for i in range(10)})
TWO_BYTE.update({0x6100 + i: f"GDB{(i + 1) % 10}" for i in range(10)})
TWO_BYTE.update({0xAA00 + i: f"Str{(i + 1) % 10}" for i in range(10)})
TWO_BYTE.update({0x6300 + i: n for i, n in enumerate(
    ["ZXscl", "ZYscl", "Xscl", "Yscl", "u(nMin)", "v(nMin)", "u(n-1)", "v(n-1)", "Zu(nMin)", "Zv(nMin)",
     "Xmin", "Xmax", "Ymin", "Ymax", "Tmin", "Tmax", "thetamin", "thetamax", "ZXmin", "ZXmax", "ZYmin", "ZYmax",
     "Ztmin", "Ztmax", "Zthetamin", "Zthetamax", "TblStart", "PlotStart", "ZPlotStart", "nMax", "ZnMax", "nMin",
     "ZnMin", "deltaTbl", "Tstep", "thetastep", "ZTstep", "Zthetastep", "deltaX", "deltaY", "XFact", "YFact"])})
TWO_BYTE.update({0x7E00 + i: n for i, n in enumerate(
    ["Sequential", "Simul", "PolarGC", "RectGC", "CoordOn", "CoordOff", "Connected", "Dot", "AxesOn", "AxesOff",
     "GridOn", "GridOff", "LabelOn", "LabelOff"])})
TWO_BYTE.update({0xBB00 + i: n for i, n in enumerate(
    ["npv(", "irr(", "bal(", "SigmaPrn(", "SigmaInt(", ">Nom(", ">Eff(", "dbd(", "lcm(", "gcd(", "randInt(",
     "randBin(", "sub(", "stdDev(", "variance(", "inString(", "normalcdf(", "invNorm(", "tcdf(", "chi2cdf(",
     "Fcdf(", "binompdf(", "binomcdf(", "poissonpdf(", "poissoncdf(", "geometpdf(", "geometcdf(", "normalpdf(",
     "tpdf(", "chi2pdf(", "Fpdf(", "randNorm(", "tvm_Pmt", "tvm_I%", "tvm_PV", "tvm_N", "tvm_FV", "conj(",
     "real(", "imag(", "angle(", "cumSum(", "expr(", "length(", "DeltaList(", "ref(", "rref(", ">Rect",
     ">Polar", "[e]"])})
TWO_BYTE.update({0xBBB0 + i + (i > 10): c for i, c in enumerate("abcdefghijklmnopqrstuvwxyz")})
TWO_BYTE.update(dict(zip(range(0xBBD1, 0xBBDB), "@#$&`;\\|_%")))

LEAD_BYTES = {0x5C, 0x5D, 0x5E, 0x60, 0x61, 0x62, 0x63, 0x7E, 0xAA, 0xBB, 0xEF}

# text -> code (a few friendlier spellings accepted as well)
TEXT = {t: c for c, t in ONE_BYTE.items()}
TEXT.update({t: c for c, t in TWO_BYTE.items()})
TEXT.update({"→": 0x04, "≠": 0x6F, "≤": 0x6D, "≥": 0x6E, "√(": 0xBC, "π": 0xAC,
             "θ": 0x5B, "²": 0x0D, "³": 0x0F, "⁻¹": 0x0C})

# Commands written without their trailing space ("Pause", "FnOff" at the end of a line) mean the same token.
for _t, _c in list(TEXT.items()):
    if _t.endswith(" ") and _t[0].isalpha() and _t.rstrip() not in TEXT:
        TEXT[_t.rstrip()] = _c
