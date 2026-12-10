"""Where everything is now, rise and set times, twilight, and what is worth looking at tonight.

`bodies(t, lat, lon)` -> list of dicts (Sun, Moon, planets) with alt/az/mag.
`rise_set(body, day, lat, lon)` -> (rise, set) local datetimes or None.
`tonight(t, lat, lon)` -> plain-English summary used by the sky app and the ghost's daily card.
"""
import datetime as dt

import astro

COMPASS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]
HORIZON = -0.833          # Sun and Moon: upper limb on the horizon, with refraction


def position(name, t, lat, lon):
    """(alt, az, magnitude or None, extra) for 'Sun', 'Moon' or a planet at time t."""
    d, s = astro.day_number(t), astro.lst(t, lon)
    if name == "Sun":
        ra, dec, _ = astro.sun(d); mag = -26.7
    elif name == "Moon":
        ra, dec, _ = astro.moon(d, lat, s); mag = -12.0
    else:
        ra, dec, _, mag = astro.planet(name, d)
    alt, az = astro.altaz(ra, dec, lat, s)
    return float(alt), float(az), mag, (ra, dec)


def bodies(t, lat, lon):
    out = []
    for name in ["Sun", "Moon"] + astro.PLANETS:
        alt, az, mag, (ra, dec) = position(name, t, lat, lon)
        out.append(dict(name=name, alt=alt, az=az, mag=mag, ra=ra, dec=dec))
    return out


def direction(az):
    return COMPASS[int((az + 22.5) % 360 // 45)]


def height(alt):
    return "low" if alt < 20 else "high" if alt > 55 else "halfway up"


def _crossings(name, start, lat, lon, h0, hours=24, step=10):
    """Times in [start, start+hours) when the body's altitude crosses h0: [(time, rising?)]."""
    out, t0 = [], start
    a0 = position(name, t0, lat, lon)[0] - h0
    for k in range(1, hours * 60 // step + 1):
        t1 = start + dt.timedelta(minutes=k * step)
        a1 = position(name, t1, lat, lon)[0] - h0
        if (a0 < 0) != (a1 < 0):
            lo, hi, alo = t0, t1, a0
            for _ in range(12):                                   # bisection to a few seconds
                mid = lo + (hi - lo) / 2
                am = position(name, mid, lat, lon)[0] - h0
                if (am < 0) == (alo < 0):
                    lo, alo = mid, am
                else:
                    hi = mid
            out.append((lo + (hi - lo) / 2, a1 > 0))
        t0, a0 = t1, a1
    return out


def local_midnight(day):
    """Start of a local calendar day (date) as an aware datetime in the machine's time zone."""
    return dt.datetime.combine(day, dt.time(0)).astimezone()


def rise_set(name, day, lat, lon, h0=HORIZON):
    """First rise and first set during the local day; None if it doesn't happen."""
    rise = sett = None
    for when, up in _crossings(name, local_midnight(day), lat, lon, h0):
        if up and rise is None:
            rise = when
        if not up and sett is None:
            sett = when
    return rise, sett


def night(t, lat, lon):
    """(dusk, dawn): astronomical-ish darkness (Sun 12 degrees down) for the evening of t's day.
    Either may be None (no darkness in high-latitude summer)."""
    start = local_midnight(t.astimezone().date()) + dt.timedelta(hours=12)
    dusk = dawn = None
    for when, up in _crossings("Sun", start, lat, lon, -12):
        if not up and dusk is None:
            dusk = when
        elif up and dusk is not None and dawn is None:
            dawn = when
    return dusk, dawn


def hhmm(t):
    return t.astimezone().strftime("%H:%M") if t else "--:--"


def planets_tonight(t, lat, lon):
    """Planets that are up during darkness tonight, brightest first: [(name, magnitude, time, alt, az)].
    The time is the first moment of the night the planet is over 20 degrees up (evening first), else its highest."""
    dusk, dawn = night(t, lat, lon)
    if dusk is None:
        dusk = local_midnight(t.astimezone().date()) + dt.timedelta(hours=21)
    if dawn is None or dawn <= dusk:
        dawn = dusk + dt.timedelta(hours=6)
    found = []
    for name in astro.PLANETS[:5]:                               # Uranus and Neptune need a telescope
        best = first = None
        k = 0
        while dusk + dt.timedelta(minutes=30 * k) <= dawn:
            when = dusk + dt.timedelta(minutes=30 * k)
            alt, az, mag, _ = position(name, when, lat, lon)
            if alt > 10 and (best is None or alt > best[3]):
                best = (name, mag, when, alt, az)
            if alt > 20 and first is None:
                first = (name, mag, when, alt, az)
            k += 1
        if first or best:
            found.append(first or best)
    return sorted(found, key=lambda b: b[1])


def tonight(t, lat, lon):
    """Lines of plain English: sun, moon, planets."""
    day = t.astimezone().date()
    sr, ss = rise_set("Sun", day, lat, lon)
    mr, ms = rise_set("Moon", day, lat, lon)
    frac, waxing, phase = astro.moon_phase(astro.day_number(t))
    lines = [f"Sun rises {hhmm(sr)}, sets {hhmm(ss)}",
             f"Moon: {phase.lower()}, {round(frac * 100)}% lit; rises {hhmm(mr)}, sets {hhmm(ms)}"]
    ps = planets_tonight(t, lat, lon)
    if ps:
        def when(w):
            h = w.astimezone().hour
            return f"from {hhmm(w)}" if h >= 12 else f"after midnight ({hhmm(w)})" if h < 4 else f"before dawn ({hhmm(w)})"
        lines.append("Planets: " + "; ".join(f"{n} {height(a)} in the {direction(z)} {when(w)}"
                                             for n, _, w, a, z in ps[:4]))
    else:
        lines.append("No bright planets are well placed tonight.")
    return lines
