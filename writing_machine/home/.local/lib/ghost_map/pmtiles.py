"""Read a PMTiles v3 archive (one file holding a whole tile pyramid; spec: github.com/protomaps/PMTiles).

Archive(path).get(z, x, y) -> the tile's bytes (gunzipped) or None. Directories are read on demand and cached.
Only gzip or uncompressed archives are supported (Protomaps builds use gzip).
"""
import gzip, os, struct, threading

HEADER = struct.Struct("<7sB11Q6B4iB2i")          # 127 bytes


def zxy_to_id(z, x, y):
    """Tile id: all tiles of lower zooms first, then the Hilbert curve position at zoom z."""
    acc = ((1 << (2 * z)) - 1) // 3
    n = 1 << z
    d, s = 0, n >> 1
    while s:
        rx = 1 if x & s else 0
        ry = 1 if y & s else 0
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:                                   # rotate the quadrant
            if rx:
                x, y = n - 1 - x, n - 1 - y
            x, y = y, x
        s >>= 1
    return acc + d


def _varints(buf):
    out, val, shift = [], 0, 0
    for b in buf:
        val |= (b & 0x7F) << shift
        if b & 0x80:
            shift += 7
        else:
            out.append(val)
            val, shift = 0, 0
    return out


def parse_directory(buf):
    """-> (ids, run_lengths, lengths, offsets) as lists."""
    v = _varints(buf)
    n = v[0]
    ids, i, acc = [], 1, 0
    for k in range(n):
        acc += v[i + k]
        ids.append(acc)
    runs = v[1 + n:1 + 2 * n]
    lengths = v[1 + 2 * n:1 + 3 * n]
    offsets = []
    for k, o in enumerate(v[1 + 3 * n:1 + 4 * n]):
        offsets.append(offsets[k - 1] + lengths[k - 1] if o == 0 and k > 0 else o - 1)
    return ids, runs, lengths, offsets


class Archive:
    def __init__(self, path):
        self.path = path
        self.fd = os.open(path, os.O_RDONLY)
        h = HEADER.unpack(os.pread(self.fd, HEADER.size, 0))
        if h[0] != b"PMTiles" or h[1] != 3:
            raise ValueError(f"{path}: not a PMTiles v3 file")
        (self.root_off, self.root_len, self.meta_off, self.meta_len, self.leaf_off, self.leaf_len,
         self.data_off, self.data_len) = h[2:10]
        self.internal_gzip, self.tile_gzip = h[14] == 2, h[15] == 2
        self.min_zoom, self.max_zoom = h[17], h[18]
        self.bounds = tuple(v / 1e7 for v in h[19:23])       # min lon, min lat, max lon, max lat
        self.lock = threading.Lock()
        self.dirs = {}                                       # (offset, length) -> parsed directory
        self.root = self._dir(self.root_off, self.root_len)

    def _read(self, off, length):
        return os.pread(self.fd, length, off)

    def _dir(self, off, length):
        key = (off, length)
        d = self.dirs.get(key)
        if d is None:
            raw = self._read(off, length)
            d = parse_directory(gzip.decompress(raw) if self.internal_gzip else raw)
            if len(self.dirs) > 200:
                self.dirs.clear()
                self.dirs[(self.root_off, self.root_len)] = self.root
            self.dirs[key] = d
        return d

    def metadata(self):
        import json
        raw = self._read(self.meta_off, self.meta_len)
        return json.loads(gzip.decompress(raw) if self.internal_gzip else raw)

    def get(self, z, x, y):
        if not self.min_zoom <= z <= self.max_zoom:
            return None
        tid = zxy_to_id(z, x, y)
        with self.lock:
            d = self.root
            for _ in range(4):                               # root, then at most a few leaf levels
                ids, runs, lengths, offsets = d
                lo, hi = 0, len(ids) - 1                     # last entry with id <= tid
                while lo <= hi:
                    mid = (lo + hi) // 2
                    if ids[mid] <= tid:
                        lo = mid + 1
                    else:
                        hi = mid - 1
                if hi < 0:
                    return None
                if runs[hi] == 0:                            # a leaf directory
                    d = self._dir(self.leaf_off + offsets[hi], lengths[hi])
                    continue
                if tid >= ids[hi] + runs[hi]:
                    return None
                raw = self._read(self.data_off + offsets[hi], lengths[hi])
                return gzip.decompress(raw) if self.tile_gzip else raw
        return None

    def close(self):
        os.close(self.fd)
