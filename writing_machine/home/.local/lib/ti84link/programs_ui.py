"""Programs: what is on the TI-84 (left), the library (middle), and what you can do with the one you tap (right).

On the TI-84: open it in the editor, run it, copy it into your library, delete it (tap Delete twice).
Library: read what it does, open it, send it, send and run it. New program: type a name, press Enter.
"""
import time

import pygame

import library
import theme as T
from ti84.basic import BasicError, compile_basic, decode
from ti84.values import PROGRAM, PROT_PROGRAM

ROW_H = 46


class ProgramsScreen:
    def __init__(self, app):
        self.app, self.screen, self.fonts, self.link = app, app.screen, app.fonts, app.link
        self.w, self.h = self.screen.get_size()
        top, bottom = T.BAR_H + 52, self.h - 12
        self.calc_box = pygame.Rect(12, top, 330, bottom - top)
        self.lib_box = pygame.Rect(354, top, 470, bottom - top)
        self.info_box = pygame.Rect(836, T.BAR_H + 10, self.w - 848, self.h - T.BAR_H - 22)
        self.on_calc, self.lib = None, library.load()
        self.chosen = None                    # ("calc", var dict) or ("lib", Program) or ("new", None)
        self.scroll = {"calc": 0, "lib": 0}
        self.new_name, self.confirm_delete, self.busy = "", 0.0, ""
        self.action_hits, self.drag = [], None

    def entered(self):
        self.lib = library.load()
        self.refresh()

    def refresh(self):
        self.busy = "Reading the TI-84's programs…"

        def done(result, error):
            self.busy = ""
            if error:
                self.app.toast(error)
            else:
                self.on_calc = sorted((v for v in result if v["type"] in (PROGRAM, PROT_PROGRAM)),
                                      key=lambda v: v["name"])
        self.link.do(lambda c: c.list_vars(), done)

    # --- actions --------------------------------------------------------------------------------------
    def actions(self):
        kind, item = self.chosen or (None, None)
        if kind == "calc":
            locked = item["type"] == PROT_PROGRAM
            return [("Open in editor", self.open_calc, not locked), ("Run on TI-84", self.run_calc, True),
                    ("Copy to my library", self.copy_calc, not locked),
                    ("Tap again to delete" if time.time() - self.confirm_delete < 4 else "Delete from TI-84",
                     self.delete_calc, True)]
        if kind == "lib":
            return [("Open in editor", self.open_lib, True), ("Send to TI-84", lambda: self.send_lib(False), True),
                    ("Send & run", lambda: self.send_lib(True), True)]
        if kind == "new":
            return [("Create", self.create, library.good_name(self.new_name))]
        return []

    def calc_name(self):
        return self.chosen[1]["name"].decode("utf-8", "replace")

    def fetch(self, then):
        name, vtype = self.calc_name(), self.chosen[1]["type"]
        self.busy = f"Reading {name}…"

        def done(data, error):
            self.busy = ""
            if error:
                self.app.toast(error)
            else:
                then(name, decode(data))
        self.link.do(lambda c: c.get_var(name, vtype), done)

    def open_calc(self):
        def opened(name, src):
            mine = next((p for p in self.lib if p.name == name), None)
            if mine:
                self.app.toast(f"Opened the TI-84's copy. Saving will replace {name} in your library.")
            self.app.open_editor(name, src, mine.title if mine else "", mine.about if mine else "",
                                 on_calc_only=True)
        self.fetch(opened)

    def copy_calc(self):
        def copied(name, src):
            library.save(name, library.header(name.title(), "Copied from the TI-84.") + src)
            self.lib = library.load()
            self.app.toast(f"{name} is now in writing/ti84.", good=True)
        self.fetch(copied)

    def run_calc(self):
        name = self.calc_name()
        self.link.run_program(name, done=lambda _, e: self.ran(name, e))

    def ran(self, name, error):
        if error:
            self.app.toast(error)
        else:
            self.app.show("Screen & keys")
            self.app.toast(f"{name} is running on the TI-84.")

    def delete_calc(self):
        if time.time() - self.confirm_delete >= 4:
            self.confirm_delete = time.time()
            return
        self.confirm_delete, name = 0.0, self.calc_name()

        def done(_, error):
            if error:
                self.app.toast(error)
            else:
                self.app.toast(f"Deleted {name} from the TI-84.")
                self.chosen = None
                self.refresh()
        self.link.do(lambda c: c.delete_program(name), done)

    def open_lib(self):
        p = self.chosen[1]
        self.app.open_editor(p.name, p.source, p.title, p.about)

    def send_lib(self, run):
        p = self.chosen[1]
        try:
            data = compile_basic(p.source)
        except BasicError as err:
            self.app.toast(f"{p.name}, {err}. Open it in the editor to fix it.")
            return
        self.busy = f"Sending {p.name}…"

        def sent(_, error):
            self.busy = ""
            if error:
                self.app.toast(error)
            elif run:
                self.link.run_program(p.name, done=lambda _, e: self.ran(p.name, e))
            else:
                self.app.toast(f"Sent {p.name} to the TI-84.", good=True)
                self.refresh()
        self.link.do(lambda c: c.send_var(p.name, PROGRAM, data), sent)

    def create(self):
        name = self.new_name
        if any(p.name == name for p in self.lib):
            self.app.toast(f"{name} is already in the library: open it instead.")
            return
        src = library.header(name.title(), "") + 'ClrHome\nDisp "HELLO"\n'
        self.app.open_editor(name, src, name.title(), "")

    # --- events ---------------------------------------------------------------------------------------
    def tap(self, x, y):
        self.drag = (x, y, y)
        for rect, label, fn, enabled in self.action_hits:
            if rect.collidepoint(x, y):
                if enabled:
                    fn()
                return
        if self.new_rect.collidepoint(x, y):
            self.chosen, self.new_name = ("new", None), ""
        elif self.refresh_rect.collidepoint(x, y):
            self.refresh()
        for which, box, items in (("calc", self.calc_box, self.on_calc or []), ("lib", self.lib_box, self.lib)):
            if box.collidepoint(x, y):
                i = int((y - box.y - 6 + self.scroll[which]) // ROW_H)
                if 0 <= i < len(items):
                    self.chosen, self.confirm_delete = (which, items[i]), 0.0

    def motion(self, x, y):
        if not self.drag:
            return
        x0, y0, last = self.drag
        for which, box in (("calc", self.calc_box), ("lib", self.lib_box)):
            if box.collidepoint(x0, y0):
                count = len(self.on_calc or []) if which == "calc" else len(self.lib)
                limit = max(0, count * ROW_H - box.h + 12)
                self.scroll[which] = max(0, min(limit, self.scroll[which] + (last - y)))
        self.drag = (x0, y0, y)

    def release(self):
        self.drag = None

    def key(self, e):
        if self.chosen and self.chosen[0] == "new":
            if e.type == pygame.TEXTINPUT and e.text.isalnum() and len(self.new_name) < 8:
                self.new_name += e.text.upper()
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_BACKSPACE:
                self.new_name = self.new_name[:-1]
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) \
                    and library.good_name(self.new_name):
                self.create()
        if e.type == pygame.MOUSEWHEEL:
            pos = pygame.mouse.get_pos()
            for which, box in (("calc", self.calc_box), ("lib", self.lib_box)):
                if box.collidepoint(pos):
                    self.scroll[which] = max(0, self.scroll[which] - 40 * e.y)

    # --- drawing --------------------------------------------------------------------------------------
    def draw(self, now):
        s, f = self.screen, self.fonts
        T.text(s, "On your TI-84", f.title, T.FG, bottomleft=(16, self.calc_box.y - 10))
        self.refresh_rect = pygame.Rect(self.calc_box.right - 100, self.calc_box.y - 44, 100, 36)
        T.button(s, f, self.refresh_rect, "Refresh", T.PANEL, font=f.small)
        T.text(s, "Library", f.title, T.FG, bottomleft=(self.lib_box.x + 4, self.lib_box.y - 10))
        self.new_rect = pygame.Rect(self.lib_box.right - 150, self.lib_box.y - 44, 150, 36)
        T.button(s, f, self.new_rect, "New program", T.PANEL, font=f.small)
        calc_rows = [(v["name"].decode("utf-8", "replace"), f"{v['size']} bytes"
                      + (", archived" if v["archived"] else "") + (", locked" if v["type"] == PROT_PROGRAM else ""))
                     for v in (self.on_calc or [])]
        empty = {"unplugged": "The TI-84 isn't plugged in.", "busy": "The TI-84 isn't answering."}
        note = self.busy or ("" if self.on_calc is not None else empty.get(self.link.state, "Reading…"))
        self.draw_list("calc", self.calc_box, calc_rows, self.on_calc or [], note)
        lib_rows = [(p.title, p.name + ("  (yours)" if p.mine else "")) for p in self.lib]
        self.draw_list("lib", self.lib_box, lib_rows, self.lib, "")
        self.draw_info(now)

    def draw_list(self, which, box, rows, items, note):
        s, f = self.screen, self.fonts
        pygame.draw.rect(s, (28, 31, 38), box, border_radius=12)
        clip = s.get_clip()
        s.set_clip(box.inflate(-4, -4))
        for i, (main, sub) in enumerate(rows):
            r = pygame.Rect(box.x + 6, box.y + 6 + i * ROW_H - self.scroll[which], box.w - 12, ROW_H - 4)
            if r.bottom < box.y or r.y > box.bottom:
                continue
            on = self.chosen is not None and self.chosen[0] == which and self.chosen[1] is items[i]
            pygame.draw.rect(s, T.BTN if on else T.PANEL, r, border_radius=8)
            T.text(s, main, f.ui, T.FG, topleft=(r.x + 12, r.y + 2))
            T.text(s, sub, f.tiny, T.DIM, bottomleft=(r.x + 12, r.bottom - 3))
        s.set_clip(clip)
        if note:
            T.text(s, note, f.small, T.WARN, center=(box.centerx, box.y + 40 + ROW_H * len(rows)))

    def draw_info(self, now):
        s, f, b = self.screen, self.fonts, self.info_box
        pygame.draw.rect(s, (28, 31, 38), b, border_radius=12)
        x, y, width = b.x + 18, b.y + 16, b.w - 36
        kind, item = self.chosen or (None, None)
        if kind is None:
            lines = ["Tap a program on the left or in the library.", "",
                     "Ready-made programs come with this app; yours are kept in writing/ti84 (backed up)."]
            title = "Programs"
        elif kind == "calc":
            title = self.calc_name()
            mine = next((p for p in self.lib if p.name == title), None)
            lines = [f"{item['size']} bytes on the TI-84."]
            if item["archived"]:
                lines.append("Archived: the TI-84 must unarchive it (2nd MEM) before it can run.")
            if mine:
                lines += ["", f"Also in the library as “{mine.title}”."]
        elif kind == "lib":
            title, lines = item.title, [f"prgm{item.name}" + ("  (your copy)" if item.mine else ""), "",
                                        item.about or "No description."]
        else:
            title = "New program"
            lines = ["Type a name: up to 8 capital letters or digits, starting with a letter. Then Create.", ""]
            box = pygame.Rect(x, y + 150, width, 54)
            pygame.draw.rect(s, (16, 18, 22), box, border_radius=8)
            caret = "_" if int(now * 2) % 2 == 0 else " "
            T.text(s, self.new_name + caret, f.big, T.WARN, midleft=(box.x + 14, box.centery))
        T.text(s, title, f.title, T.FG, topleft=(x, y))
        y += 40
        for para in lines:
            for line in T.wrap(f.ui, para, width):
                T.text(s, line, f.ui, T.DIM if para.startswith("prgm") else T.FG, topleft=(x, y))
                y += 26
        self.action_hits = []
        by = b.bottom - 16
        for label, fn, enabled in reversed(self.actions()):
            r = pygame.Rect(x, by - 52, width, 52)
            colour = T.BAD if label.startswith("Tap again") else (T.ACCENT if label.startswith(("Send & run", "Run")) else T.BTN)
            T.button(s, f, r, label, colour, T.BG if colour in (T.ACCENT, T.BAD) else T.FG, enabled)
            self.action_hits.append((r, label, fn, enabled))
            by -= 62
        if self.busy:
            T.text(s, self.busy, f.small, T.WARN, bottomleft=(x, by - 4))
