"""The writing machine's ghost, drawn once as SVG (the same friendly ghost as the boot screen).

ghost_svg(height=None, mood="happy", body=BODY) -> SVG text. Moods:
  happy (smile), calm (small smile), surprised (round mouth), sleepy (closed eyes), wink, sad.
Web pages embed the SVG directly; pygame apps use pygame_ghost.ghost_surface().
"""
BODY, OUTLINE, INK, CHEEK, SHINE = "#eceff6", "#d4d9e4", "#2a2e3a", "#f4b4c2", "#ffffff"
MOODS = ("happy", "calm", "surprised", "sleepy", "wink", "sad")

_BODY_PATH = ("M8 52 A42 42 0 0 1 92 52 L92 104 a8.4 8.4 0 0 1 -16.8 0 a8.4 8.4 0 0 1 -16.8 0 "
              "a8.4 8.4 0 0 1 -16.8 0 a8.4 8.4 0 0 1 -16.8 0 a8.4 8.4 0 0 1 -16.8 0 Z")


def _eyes(mood):
    open_eye = ('<ellipse cx="{x}" cy="52" rx="6.5" ry="8" fill="{ink}"/>'
                '<circle cx="{hx}" cy="48.5" r="2.3" fill="{shine}"/>')
    closed = '<path d="M{a} 53 Q{x} 58 {b} 53" stroke="{ink}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    out = []
    for i, x in enumerate((35, 65)):
        shut = mood == "sleepy" or (mood == "wink" and i == 1)
        tpl = closed if shut else open_eye
        out.append(tpl.format(x=x, hx=x + 2, a=x - 6, b=x + 6, ink=INK, shine=SHINE))
    return "".join(out)


def _mouth(mood):
    if mood == "surprised":
        return f'<ellipse cx="50" cy="70" rx="4" ry="5" fill="{INK}"/>'
    if mood == "sad":
        return f'<path d="M43 71 Q50 65 57 71" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    if mood == "sleepy":
        return f'<path d="M46 68 Q50 70 54 68" stroke="{INK}" stroke-width="2.5" fill="none" stroke-linecap="round"/>'
    width = 7 if mood in ("happy", "wink") else 5
    return (f'<path d="M{50 - width} 66 Q50 {74 if mood != "calm" else 71} {50 + width} 66" stroke="{INK}" '
            'stroke-width="3" fill="none" stroke-linecap="round"/>')


def ghost_svg(height=None, mood="happy", body=BODY):
    size = f' width="{round(height * 100 / 120)}" height="{round(height)}"' if height else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 120"{size}>'
            f'<path d="{_BODY_PATH}" fill="{body}" stroke="{OUTLINE}" stroke-width="1.5"/>'
            f'<ellipse cx="26" cy="64" rx="6" ry="3.6" fill="{CHEEK}" opacity="0.85"/>'
            f'<ellipse cx="74" cy="64" rx="6" ry="3.6" fill="{CHEEK}" opacity="0.85"/>'
            f'{_eyes(mood)}{_mouth(mood)}</svg>')
