"""Decode Mapbox Vector Tiles (protobuf; spec: github.com/mapbox/vector-tile-spec) without extra packages.

decode(data, wanted=None, keys_wanted=None) -> {layer name: Layer} (see Layer). Geometry varints of a whole
layer are decoded at once with numpy, and property values only when kept: per-feature work in Python was most
of the time otherwise.
"""
import struct

import numpy as np

_F32, _F64 = struct.Struct("<f"), struct.Struct("<d")


def _varint(buf, i):
    b = buf[i]
    if b < 0x80:
        return b, i + 1
    val, shift = b & 0x7F, 7
    while True:
        i += 1
        b = buf[i]
        val |= (b & 0x7F) << shift
        if b < 0x80:
            return val, i + 1
        shift += 7


def _fields(buf, start, end):
    """Yield (field number, wire type, value or (start, end) for length-delimited)."""
    i = start
    while i < end:
        key, i = _varint(buf, i)
        f, wt = key >> 3, key & 7
        if wt == 0:
            v, i = _varint(buf, i)
            yield f, 0, v
        elif wt == 2:
            n, i = _varint(buf, i)
            yield f, 2, (i, i + n)
            i += n
        elif wt == 5:
            yield f, 5, (i, i + 4)
            i += 4
        elif wt == 1:
            yield f, 1, (i, i + 8)
            i += 8
        else:
            raise ValueError("bad wire type")


def _value(buf, s, e):
    for f, wt, v in _fields(buf, s, e):
        if f == 1:
            return bytes(buf[v[0]:v[1]]).decode("utf-8", "replace")
        if f == 2:
            return _F32.unpack_from(buf, v[0])[0]
        if f == 3:
            return _F64.unpack_from(buf, v[0])[0]
        if f in (4, 5):
            return v
        if f == 6:
            return (v >> 1) ^ -(v & 1)
        if f == 7:
            return bool(v)
    return None


def _packed(buf, s, e):
    """All varints in buf[s:e] as an int64 numpy array."""
    b = np.frombuffer(buf, np.uint8, e - s, s)
    if not len(b):
        return np.zeros(0, np.int64)
    if (b < 0x80).all():
        return b.astype(np.int64)
    ends = np.flatnonzero(b < 0x80)
    group = np.zeros(len(b), np.int64)
    group[ends[:-1] + 1] = 1
    group = np.cumsum(group)
    first = np.r_[0, ends[:-1] + 1]
    shift = np.arange(len(b)) - first[group]
    return np.bincount(group, weights=(b & 0x7F).astype(np.float64) * np.exp2(7.0 * shift)).astype(np.int64)


class Layer:
    """One layer of a tile. Feature i: types[i] (1 point, 2 line, 3 polygon), props[i] (dict), parts
    fpart[i]..fpart[i+1]. Part k is coords[pstart[k]:pstart[k + 1]] (float32, 0..1 tile units, y down);
    for polygons, hole[k] is True for inner rings (holes)."""
    __slots__ = ("name", "extent", "types", "props", "fpart", "coords", "pstart", "hole")

    def __len__(self):
        return len(self.types)


def _walk(v, a, b, ranges, fpart_counts):
    """Walk one feature's commands v[a:b]; append (param start, param end, new part?) and count its parts."""
    i, parts = a, 0
    while i < b:
        c = v[i]; i += 1
        op, count = c & 7, c >> 3
        if op == 7:
            continue
        if op == 1:
            for k in range(count):                    # each MoveTo point starts a part
                ranges.append((i + 2 * k, i + 2 * k + 2, True))
            parts += count
        else:
            ranges.append((i, i + 2 * count, False))
        i += 2 * count
    fpart_counts.append(parts)


def _layer_geometry(buf, geoms, types, layer):
    """Decode the geometry of every feature of a layer in one numpy pass."""
    joined = b"".join(bytes(buf[s:e]) for s, e in geoms)
    raw = np.frombuffer(joined, np.uint8)
    v = _packed(joined, 0, len(joined))
    # index of the first varint of each feature
    term = np.r_[0, np.cumsum(raw < 0x80)]
    byte_ends = np.cumsum([e - s for s, e in geoms])
    vend = term[byte_ends].tolist()
    vl = v.tolist()
    ranges, counts, a = [], [], 0
    for b in vend:
        _walk(vl, a, b, ranges, counts)
        a = b
    if not ranges:
        layer.coords = np.zeros((0, 2), np.float32)
        layer.pstart = np.zeros(1, np.int64)
        layer.fpart = [0] * (len(geoms) + 1)
        layer.hole = np.zeros(0, bool)
        return
    r = np.array([(p, q) for p, q, _ in ranges], np.int64)
    lens = (r[:, 1] - r[:, 0]) // 2
    width = r[:, 1] - r[:, 0]
    idx = np.repeat(r[:, 0] - np.r_[0, np.cumsum(width)[:-1]], width) + np.arange(width.sum())
    p = v[idx]
    d = ((p >> 1) ^ -(p & 1)).reshape(-1, 2)
    xy = np.cumsum(d, axis=0)
    # the cursor restarts at 0 for each feature: subtract the running sum before each feature's first point
    feat_of_part = np.repeat(np.arange(len(counts)), counts)
    newpart = np.array([n for _, _, n in ranges], bool)
    feat_of_pt = np.repeat(feat_of_part[np.cumsum(newpart) - 1], lens)
    first = np.r_[True, feat_of_pt[1:] != feat_of_pt[:-1]]
    base = np.maximum.accumulate(np.where(first, np.arange(len(xy)), 0))
    xy = xy - (xy[base] - d[base])
    ext = float(layer.extent)
    layer.coords = (xy / ext).astype(np.float32)
    pstart_pts = np.r_[0, np.cumsum(lens)]
    layer.pstart = pstart_pts[np.r_[np.flatnonzero(newpart), len(ranges)]]
    layer.fpart = np.r_[0, np.cumsum(counts)].tolist()
    k = len(layer.pstart) - 1
    hole = np.zeros(k, bool)
    if k and 3 in types:
        c = layer.coords.astype(np.float64)
        x, y = c[:, 0], c[:, 1]
        nxt = np.arange(len(c)) + 1
        last = layer.pstart[1:] - 1
        nxt[last] = layer.pstart[:-1]                  # close each ring
        cross = x * y[nxt] - x[nxt] * y
        area = np.add.reduceat(cross, layer.pstart[:-1]) if len(c) else np.zeros(k)
        hole = area < 0                                # exterior rings have positive area (y down)
    layer.hole = hole


def decode(data, wanted=None, keys_wanted=None):
    """wanted: layer names to decode (None = all); keys_wanted: property names to keep (None = all)."""
    buf = memoryview(data)
    out = {}
    for f, wt, (ls, le) in _fields(buf, 0, len(buf)):
        if f != 3:
            continue
        name, extent, feats, keys, vals = None, 4096, [], [], []
        for lf, lwt, lv in _fields(buf, ls, le):
            if lf == 1:
                name = bytes(buf[lv[0]:lv[1]]).decode()
                if wanted is not None and name not in wanted:
                    break
            elif lf == 2:
                feats.append(lv)
            elif lf == 3:
                keys.append(bytes(buf[lv[0]:lv[1]]).decode("utf-8", "replace"))
            elif lf == 4:
                vals.append(lv)                       # decoded only when used
            elif lf == 5:
                extent = lv
        if name is None or (wanted is not None and name not in wanted):
            continue
        keep = [keys_wanted is None or k in keys_wanted for k in keys]
        cache = {}
        layer = Layer()
        layer.name, layer.extent, layer.types, layer.props = name, extent, [], []
        geoms = []
        for fs, fe in feats:
            ftype, props, geom = 0, {}, (0, 0)
            for ff, fwt, fv in _fields(buf, fs, fe):
                if ff == 3:
                    ftype = fv
                elif ff == 4:
                    geom = fv
                elif ff == 2:
                    j, e = fv
                    while j < e:
                        kk, j = _varint(buf, j)
                        vv, j = _varint(buf, j)
                        if keep[kk]:
                            val = cache.get(vv)
                            if val is None:
                                val = cache[vv] = _value(buf, *vals[vv])
                            props[keys[kk]] = val
            layer.types.append(ftype)
            layer.props.append(props)
            geoms.append(geom)
        _layer_geometry(buf, geoms, set(layer.types), layer)
        out[name] = layer
    return out
