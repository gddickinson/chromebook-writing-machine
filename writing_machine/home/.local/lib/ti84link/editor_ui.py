"""Program editor: TI-BASIC as plain text, with a palette of commands, checking, saving, sending and running.

Type normally; the palette on the right inserts commands at the cursor. Spellings: -> store, != <= >=, sqrt( pi,
x^2. Lines starting with "# " are notes for you (the calculator never sees them).
Ctrl+S saves to ~/writing/ti84 (backed up). Check translates the program and points at the first line it
can't understand. Send puts it on the TI-84; Send & run also starts it there (then use Screen & keys).
"""
import re
import time

import pygame

import library
import theme as T
from ti84.basic import BasicError, compile_basic
from ti84.tokens import TEXT
from ti84.values import PROGRAM

PALETTE = ["->", "Disp ", "Input ", "Prompt ", "Output(", "ClrHome", "Pause ", "If ", "Then", "Else", "End",
           "For(", "While ", "Repeat ", "Lbl ", "Goto ", "Menu(", "getKey", "randInt(", "rand", "int(", "abs(",
           "round(", "sqrt(", "pi", "!=", "<=", ">=", " and ", " or ", "not(", "ClrDraw", "Text(", "Line(",
           "Pt-On(", "Circle(", "AxesOff", "Str1", "L1", "dim(", "sum(", "mean(", "seq(", "Stop"]
WORDS = sorted((t for t in TEXT if len(t.strip()) > 2 and t.strip()[0].isalpha()), key=len, reverse=True)
WORD_RE = re.compile("|".join(re.escape(w) for w in WORDS))
STR_RE = re.compile(r'"[^"\n]*("|$)')
GUTTER = 52


class Editor:
    def __init__(self, app, name, source, title="", about="", on_calc_only=False):
        self.app, self.screen, self.fonts, self.link = app, app.screen, app.fonts, app.link
        self.w, self.h = self.screen.get_size()
        self.name, self.title, self.about = name, title or name.title(), about
        self.lines = source.split("\n") or [""]
        self.row = self.col = self.top = 0
        self.saved_text, self.leaving = source, 0.0
        self.bad_line, self.status = None, ("Unsaved: only on the TI-84 so far." if on_calc_only else "")
        self.box = pygame.Rect(12, T.BAR_H + 10, self.w - 300, self.h - T.BAR_H - 22)
        self.cw, self.lh = self.fonts.mono.size("M")[0], self.fonts.mono.get_linesize() + 2
        self.rows_shown = (self.box.h - 16) // self.lh
        self.palette = []
        px, py, pw = self.box.right + 12, T.BAR_H + 10, (self.w - self.box.right - 36) // 3
        for i, tok in enumerate(PALETTE):
            r = pygame.Rect(px + (i % 3) * (pw + 6), py + (i // 3) * 31, pw, 27)
            self.palette.append((r, tok))
        self.drag_y = None

    def bar_buttons(self):
        return [("Check", self.check), ("Save", self.save), ("Send", lambda: self.send(False)),
                ("Send & run", lambda: self.send(True)), ("Back", self.back)]

    # --- text -----------------------------------------------------------------------------------------
    def source(self):
        return "\n".join(self.lines)

    def insert(self, s):
        self.bad_line = None
        line = self.lines[self.row]
        parts = (line[:self.col] + s + line[self.col:]).split("\n")
        tail = len(line) - self.col
        self.lines[self.row:self.row + 1] = parts
        self.row += len(parts) - 1
        self.col = len(self.lines[self.row]) - tail
        self.follow()

    def backspace(self):
        if self.col:
            line = self.lines[self.row]
            self.lines[self.row] = line[:self.col - 1] + line[self.col:]
            self.col -= 1
        elif self.row:
            self.col = len(self.lines[self.row - 1])
            self.lines[self.row - 1] += self.lines.pop(self.row)
            self.row -= 1
        self.follow()

    def delete(self):
        line = self.lines[self.row]
        if self.col < len(line):
            self.lines[self.row] = line[:self.col] + line[self.col + 1:]
        elif self.row + 1 < len(self.lines):
            self.lines[self.row] += self.lines.pop(self.row + 1)

    def move(self, drow=0, dcol=0):
        if dcol:
            self.col += dcol
            if self.col < 0 and self.row:
                self.row -= 1
                self.col = len(self.lines[self.row])
            elif self.col > len(self.lines[self.row]) and self.row + 1 < len(self.lines):
                self.row, self.col = self.row + 1, 0
        self.row = max(0, min(len(self.lines) - 1, self.row + drow))
        self.col = max(0, min(len(self.lines[self.row]), self.col))
        self.follow()

    def follow(self):
        if self.row < self.top:
            self.top = self.row
        elif self.row >= self.top + self.rows_shown:
            self.top = self.row - self.rows_shown + 1

    # --- actions --------------------------------------------------------------------------------------
    def compiled(self):
        try:
            data = compile_basic(self.source())
            self.bad_line = None
            return data
        except BasicError as err:
            self.bad_line = min(err.line - 1, len(self.lines) - 1)
            self.row, self.col = self.bad_line, 0
            self.follow()
            self.status = f"Line {err.line}: {str(err).split(': ', 1)[1]}"
            return None

    def check(self):
        data = self.compiled()
        if data:
            self.status = f"Looks fine: {len(data) - 2} bytes on the calculator."

    def save(self):
        if not library.good_name(self.name):
            self.status = "The name must be 1-8 capital letters or digits, starting with a letter."
            return False
        src = self.source()
        if not src.startswith("# TITLE:"):
            src = library.header(self.title, self.about) + src
            self.lines = src.split("\n")
        library.save(self.name, src)
        self.saved_text = self.source()
        self.status = f"Saved as writing/ti84/{self.name}.bas"
        return True

    def send(self, run):
        data = self.compiled()
        if not data:
            return
        name = self.name

        def job(c):
            c.send_var(name, PROGRAM, data)
            return True

        def sent(_, error):
            if error:
                self.status = error
            elif run:
                self.status = f"Sent; starting {name} on the TI-84…"
                self.link.run_program(name, done=lambda _, e: self.ran(e))
            else:
                self.status = f"Sent {name} to the TI-84 ({len(data) - 2} bytes)."
        self.status = "Sending…"
        self.link.do(job, sent)

    def ran(self, error):
        if error:
            self.status = error
        else:
            self.app.show("Screen & keys")
            self.app.toast(f"{self.name} is running on the TI-84. Use the keys here or on the calculator.")

    def back(self):
        if self.source() != self.saved_text and time.time() - self.leaving > 4:
            self.leaving = time.time()
            self.status = "Not saved. Press Back (or Esc) again to leave without saving, or Save first."
            return
        self.app.close_editor()

    # --- events ---------------------------------------------------------------------------------------
    def tap(self, x, y):
        for r, tok in self.palette:
            if r.collidepoint(x, y):
                self.insert(tok)
                return
        if self.box.collidepoint(x, y):
            row = self.top + int((y - self.box.y - 8) // self.lh)
            self.row = max(0, min(len(self.lines) - 1, row))
            self.col = max(0, min(len(self.lines[self.row]), round((x - self.box.x - GUTTER) / self.cw)))
            self.drag_y = y

    def drag(self, y):
        if self.drag_y is not None and abs(y - self.drag_y) >= self.lh:
            steps = int((self.drag_y - y) / self.lh)
            self.scroll(steps)
            self.drag_y -= steps * self.lh

    def scroll(self, steps):
        self.top = max(0, min(max(0, len(self.lines) - self.rows_shown // 2), self.top + steps))

    def key(self, e):
        if e.type == pygame.TEXTINPUT:
            self.insert(e.text)
            return
        if e.type == pygame.MOUSEWHEEL:
            self.scroll(-3 * e.y)
            return
        if e.type != pygame.KEYDOWN:
            return
        ctrl = e.mod & pygame.KMOD_CTRL
        k = e.key
        if ctrl and k == pygame.K_s:
            self.save()
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.insert("\n")
        elif k == pygame.K_BACKSPACE:
            self.backspace()
        elif k == pygame.K_DELETE:
            self.delete()
        elif k == pygame.K_LEFT:
            self.move(dcol=-1)
        elif k == pygame.K_RIGHT:
            self.move(dcol=1)
        elif k == pygame.K_UP:
            self.move(drow=-1)
        elif k == pygame.K_DOWN:
            self.move(drow=1)
        elif k == pygame.K_HOME:
            self.col = 0
        elif k == pygame.K_END:
            self.col = len(self.lines[self.row])
        elif k == pygame.K_PAGEUP:
            self.move(drow=-self.rows_shown)
        elif k == pygame.K_PAGEDOWN:
            self.move(drow=self.rows_shown)
        elif k == pygame.K_ESCAPE:
            self.back()

    # --- drawing --------------------------------------------------------------------------------------
    def draw_line(self, s, x, y, line):
        if line.startswith("#"):
            T.text(s, line, self.fonts.mono, T.DIM, topleft=(x, y))
            return
        colours = [T.FG] * len(line)
        for m in WORD_RE.finditer(line):
            colours[m.start():m.end()] = [T.ACCENT] * (m.end() - m.start())
        for m in STR_RE.finditer(line):
            colours[m.start():m.end()] = [T.GOOD] * (m.end() - m.start())
        start = 0
        for i in range(1, len(line) + 1):
            if i == len(line) or colours[i] != colours[start]:
                T.text(s, line[start:i], self.fonts.mono, colours[start], topleft=(x + start * self.cw, y))
                start = i

    def draw(self, now):
        s, f, b = self.screen, self.fonts, self.box
        pygame.draw.rect(s, (16, 18, 22), b, border_radius=12)
        clip = s.get_clip()
        s.set_clip(b.inflate(-4, -4))
        for i in range(self.rows_shown + 1):
            n = self.top + i
            if n >= len(self.lines):
                break
            y = b.y + 8 + i * self.lh
            if n == self.bad_line:
                pygame.draw.rect(s, (70, 36, 40), (b.x + 4, y - 1, b.w - 8, self.lh))
            T.text(s, str(n + 1), f.mono_small, (80, 86, 98), topright=(b.x + GUTTER - 12, y + 2))
            self.draw_line(s, b.x + GUTTER, y, self.lines[n])
            if n == self.row and int(now * 2) % 2 == 0:
                cx = b.x + GUTTER + self.col * self.cw
                pygame.draw.line(s, T.WARN, (cx, y), (cx, y + self.lh - 3), 2)
        s.set_clip(clip)
        for r, tok in self.palette:
            pygame.draw.rect(s, T.PANEL, r, border_radius=6)
            T.text(s, tok.strip() or tok, f.small, T.FG, center=r.center)
        changed = "  (not saved)" if self.source() != self.saved_text else ""
        T.text(s, f"prgm{self.name}{changed}", f.ui, T.WARN if changed else T.DIM,
               topleft=(self.box.right + 12, self.palette[-1][0].bottom + 20))
        colour = T.BAD if self.bad_line is not None else T.DIM
        for i, line in enumerate(T.wrap(f.small, self.status, self.w - self.box.right - 24)[:6]):
            T.text(s, line, f.small, colour, topleft=(self.box.right + 12, self.palette[-1][0].bottom + 52 + i * 20))
