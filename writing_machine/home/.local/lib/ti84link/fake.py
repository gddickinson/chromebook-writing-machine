"""A pretend TI-84 for --screenshot tests: FakeCalc answers like Calc, and screenshots() renders every screen."""
import os
import time

import numpy as np
import pygame

from ti84.basic import compile_basic
from ti84.values import LIST, PROGRAM, REAL, var_name


class FakeCalc:
    def __init__(self):
        self.vars = {
            ("SNAKE", PROGRAM): compile_basic('ClrHome\nDisp "SNAKE"'),
            ("PRIMES", PROGRAM): compile_basic('Prompt N\nDisp N'),
            ("A", REAL): None, ("B", REAL): None, ("N", REAL): None,
            (var_name("L1"), LIST): [2.1, 3.9, 6.2, 7.8, 10.1, 12.2, 13.8, 16.1],
            (var_name("L2"), LIST): [1, 2, 3, 4, 5, 6, 7, 8],
        }
        self.reals = {"A": 42.0, "B": 3.14159265, "N": 1729.0}
        self.lines = ["6*7", "              42", "sqrt(2)", "    1.414213562", ""]

    def screen(self):
        surf = pygame.Surface((96, 64))
        surf.fill((255, 255, 255))
        font = pygame.font.SysFont("DejaVu Sans Mono", 9)
        for i, line in enumerate(self.lines):
            surf.blit(font.render(line, False, (0, 0, 0)), (1, 1 + i * 8))
        arr = pygame.surfarray.array3d(surf).transpose(1, 0, 2)
        return (arr[..., 0] < 128).astype(np.uint8)

    def key(self, *names):
        time.sleep(0.02)

    def list_vars(self):
        return [{"name": n.encode(), "size": 9 if t == REAL else 40, "type": t, "archived": False, "version": 0}
                for n, t in self.vars]

    def get_var(self, name, vtype):
        return self.vars[(name, vtype)]

    def send_var(self, name, vtype, data):
        self.vars[(name, vtype)] = data

    def get_real(self, name):
        return self.reals[name]

    def get_list(self, name):
        return self.vars[(var_name(name), LIST)]

    def launch_by_name(self, name):
        pass

    def delete_program(self, name):
        self.vars.pop((name, PROGRAM), None)


def settle(app, seconds=0.6):
    end = time.time() + seconds
    while time.time() < end:
        app.link.poll()
        time.sleep(0.03)


def screenshots(App, screen, Link, prefix):
    import library
    library.MINE = "/tmp/ti84link-shot-library"           # never write to ~/writing in a test
    link = Link(fake=FakeCalc())
    link.start()
    app = App(screen, link)
    out = []

    def snap(name):
        app.draw(time.time())
        path = f"{prefix}-{name}.png"
        pygame.image.save(screen, path)
        out.append(path)

    settle(app)
    app.screens["Screen & keys"].shift = "2nd"
    snap("mirror")
    app.screens["Screen & keys"].shift = None
    app.show("Programs")
    settle(app)
    progs = app.screens["Programs"]
    if progs.lib:
        progs.chosen = ("lib", progs.lib[0])
    snap("programs")
    progs.chosen = ("calc", progs.on_calc[0])
    snap("programs-calc")
    if progs.lib:
        p = next((p for p in progs.lib if p.name == "SNAKE"), progs.lib[0])
        app.open_editor(p.name, p.source, p.title, p.about)
        snap("editor")
        app.editor.lines.append("Disp €")
        app.editor.check()
        snap("editor-error")
    app.show("Numbers & lists")
    settle(app)
    snap("vars")
    app.screens["Numbers & lists"].mode = "scatter"
    snap("vars-scatter")
    link.stop()
    for p in out:
        print("saved", p)
    return 0
