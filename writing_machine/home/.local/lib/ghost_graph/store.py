"""Saving: graphs as JSON and pictures as PNG in ~/writing/graphs (inside ~/writing, so they are backed up).

save_graph(graph, name) -> path; list_graphs() -> [(name, path, mtime)] newest first; load_graph(path) -> Graph.
save_picture(surface, name) -> path (a PNG of the graph area, to put in documents).
State (the last graph, so the app reopens where you left off): ~/.local/share/ghost_graph/last.json.
"""
import json
import os
import re
import time

import pygame

from model import Graph

DIR = os.path.expanduser("~/writing/graphs")
STATE = os.path.expanduser("~/.local/share/ghost_graph/last.json")


def safe_name(name):
    name = re.sub(r"[^\w\- ]+", "", name).strip()[:60]
    return name or time.strftime("graph-%Y-%m-%d-%H%M")


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)


def save_graph(graph, name):
    name = safe_name(name)
    graph.title = name
    path = os.path.join(DIR, name + ".json")
    _write(path, json.dumps(graph.to_json(), indent=1))
    return path


def list_graphs():
    try:
        files = [f for f in os.listdir(DIR) if f.endswith(".json")]
    except OSError:
        return []
    out = [(f[:-5], os.path.join(DIR, f), os.path.getmtime(os.path.join(DIR, f))) for f in files]
    return sorted(out, key=lambda t: t[2], reverse=True)


def load_graph(path):
    with open(path) as fh:
        return Graph.from_json(json.load(fh))


def save_picture(surface, name):
    os.makedirs(DIR, exist_ok=True)
    path = os.path.join(DIR, safe_name(name) + ".png")
    pygame.image.save(surface, path)
    return path


def save_state(graph):
    try:
        _write(STATE, json.dumps(graph.to_json()))
    except OSError:
        pass


def load_state():
    try:
        with open(STATE) as fh:
            return Graph.from_json(json.load(fh))
    except (OSError, ValueError, KeyError, TypeError):
        return None
