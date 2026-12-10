"""Preset drum patterns and arrangements.

A pattern row is a string, one character per step: "." off, "o" soft, "x" normal, "X" accent.
steps = steps per bar; beats = beats per bar (4, or 3 for a waltz). 16 steps of 4/4 = sixteenth notes,
12 steps of 4/4 = triplets (shuffle). swing (0..0.5) delays every second step.
"""

PATTERNS = {
    "Rock": dict(tempo=112, kit="Acoustic", rows={
        "kick": "x.......x.x.....", "snare": "....X.......X...", "hat": "x.x.x.x.x.x.x.x."}),
    "Pop": dict(tempo=100, kit="Acoustic", rows={
        "kick": "x.....x.x.......", "snare": "....X.......X...", "hat": "x.o.x.o.x.o.x.o.",
        "perc": "..............x."}),
    "Funk": dict(tempo=100, swing=0.08, kit="Acoustic", rows={
        "kick": "x..x..x...x..x..", "snare": "....X..o.o..X..o", "hat": "XxxxXxxxXxxxXxxx",
        "open": "..............x."}),
    "Disco": dict(tempo=118, kit="909", rows={
        "kick": "x...x...x...x...", "snare": "....x.......x...", "hat": "x...x...x...x...",
        "open": "..x...x...x...x.", "clap": "....x.......x..."}),
    "House": dict(tempo=122, kit="909", rows={
        "kick": "X...X...X...X...", "clap": "....x.......x...", "hat": "o.o.o.o.o.o.o.o.",
        "open": "..x...x...x...x.", "perc": "...o......o....."}),
    "Techno": dict(tempo=128, kit="909", rows={
        "kick": "X...X...X...X...", "hat": "..x...x...x...x.", "open": "..o...o...o...o.",
        "clap": "....x.......x...", "perc": "o..o..o..o..o.o."}),
    "Hip-hop": dict(tempo=90, swing=0.12, kit="Lo-fi", rows={
        "kick": "x......x.x......", "snare": "....X.......X...", "hat": "x.x.x.x.x.x.x.x."}),
    "Lo-fi chill": dict(tempo=80, swing=0.15, kit="Lo-fi", rows={
        "kick": "x......x..x.....", "snare": "....x.......x...", "hat": "x.o.x.o.x.o.x.oo",
        "perc": ".........o......"}),
    "Trap": dict(tempo=140, kit="808", rows={
        "kick": "X......x..x.....", "clap": "........X.......", "hat": "x.x.x.x.xxx.x.xx",
        "open": "..............o."}),
    "Electro": dict(tempo=126, kit="808", rows={
        "kick": "x.....x...x.....", "clap": "....x.......x...", "hat": "x.x.x.x.x.x.x.x.",
        "perc": "...x......x....."}),
    "Breakbeat": dict(tempo=132, kit="Acoustic", rows={
        "kick": "x.x.......xx....", "snare": "....X..x.x..X..x", "hat": "x.x.x.x.x.x.x.x."}),
    "Drum & bass": dict(tempo=172, kit="Electro", rows={
        "kick": "x.........x.....", "snare": "....X.......X...", "hat": "x.x.x.x.x.x.x.x.",
        "open": ".......o........"}),
    "Reggae": dict(tempo=76, swing=0.1, kit="Acoustic", rows={
        "kick": "........X.......", "clap": "........x.......", "hat": "x.x.x.x.x.x.x.x.",
        "perc": "..o...o...o...o."}),
    "Afrobeat": dict(tempo=110, kit="Acoustic", rows={
        "kick": "x.....x...x.x...", "snare": "....x.......x..o", "hat": "x.xxx.xxx.xxx.xx",
        "perc": "x..x..x...x.x..."}),
    "Bossa nova": dict(tempo=130, kit="Hand drums", rows={
        "kick": "x..xx..xx..xx..x", "clap": "x..x..x...x..x..", "hat": "xxxxxxxxxxxxxxxx"}),
    "Latin": dict(tempo=104, kit="Hand drums", rows={
        "kick": "x..x....x..x....", "snare": "....x.......x.x.", "tom_lo": "......x.......x.",
        "tom_hi": "..x.......x.....", "hat": "xoxoxoxoxoxoxoxo", "perc": "x.x.xx.x.x.xx.x."}),
    "Shuffle": dict(tempo=96, steps=12, kit="Acoustic", rows={
        "kick": "x.....x.....", "snare": "...X.....X..", "hat": "x.xx.xx.xx.x"}),
    "Waltz": dict(tempo=90, beats=3, steps=12, kit="Soft", rows={
        "kick": "x...........", "snare": "....x...x...", "hat": "x.o.x.o.x.o."}),
    "Ambient pulse": dict(tempo=70, kit="Soft", rows={
        "kick": "x.......o.......", "hat": "..o...o...o...o.", "perc": "......o.......o.",
        "tom_lo": "...........o...."}),
    "Heartbeat": dict(tempo=64, kit="Soft", rows={
        "kick": "x..o............"}),
}

# Arrangements: what happens bar by bar. Each entry is (level, fill?) for one bar; the list repeats.
# Levels: 0 sparse, 1 light, 2 as written, 3 full. "auto" levels follow your playing instead.
ARRANGEMENTS = {
    "Steady": [(2, False)],
    "Fill every 4": [(2, False)] * 3 + [(2, True)],
    "Fill every 8": [(2, False)] * 7 + [(2, True)],
    "Build up": [(0, False), (0, False), (1, False), (1, True), (2, False), (2, True), (3, False), (3, True)],
    "Verse / chorus": [(1, False)] * 3 + [(1, True)] + [(3, False)] * 3 + [(3, True)],
    "Breakdown": [(2, False)] * 3 + [(2, True), (0, False), (0, False), (1, False), (1, True)],
    "Song (My grooves)": [(2, False)] * 3 + [(2, True)],      # plays your saved grooves in turn
}
LEVEL_NAMES = ["Sparse", "Light", "Normal", "Full"]
