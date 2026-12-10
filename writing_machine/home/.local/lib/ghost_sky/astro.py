"""Positions of the Sun, Moon and planets, and of stars on the sky, for a place and time. Pure Python + numpy, offline.

Method: Paul Schlyter, "How to compute planetary positions" (stjarnhimlen.se): orbital elements with the main
perturbations, accurate to a few arcminutes (the Moon to about 0.1 degree), plenty for a naked-eye sky chart.
Angles are in degrees unless the name says rad. Times are aware datetimes (UTC inside).
"""
import datetime as dt
import math

import numpy as np

PLANETS = ["Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]
# name: (N, N rate, i, i rate, w, w rate, a, a rate, e, e rate, M, M rate) per day since 2000 Jan 0.0 UT
ELEMENTS = {
    "Mercury": (48.3313, 3.24587e-5, 7.0047, 5.00e-8, 29.1241, 1.01444e-5, 0.387098, 0, 0.205635, 5.59e-10, 168.6562, 4.0923344368),
    "Venus":   (76.6799, 2.46590e-5, 3.3946, 2.75e-8, 54.8910, 1.38374e-5, 0.723330, 0, 0.006773, -1.302e-9, 48.0052, 1.6021302244),
    "Mars":    (49.5574, 2.11081e-5, 1.8497, -1.78e-8, 286.5016, 2.92961e-5, 1.523688, 0, 0.093405, 2.516e-9, 18.6021, 0.5240207766),
    "Jupiter": (100.4542, 2.76854e-5, 1.3030, -1.557e-7, 273.8777, 1.64505e-5, 5.20256, 0, 0.048498, 4.469e-9, 19.8950, 0.0830853001),
    "Saturn":  (113.6634, 2.38980e-5, 2.4886, -1.081e-7, 339.3939, 2.97661e-5, 9.55475, 0, 0.055546, -9.499e-9, 316.9670, 0.0334442282),
    "Uranus":  (74.0005, 1.3978e-5, 0.7733, 1.9e-8, 96.6612, 3.0565e-5, 19.18171, -1.55e-8, 0.047318, 7.45e-9, 142.5905, 0.011725806),
    "Neptune": (131.7806, 3.0173e-5, 1.7700, -2.55e-7, 272.8461, -6.027e-6, 30.05826, 3.313e-8, 0.008606, 2.15e-9, 260.2471, 0.005995147),
}
MAG = {"Mercury": (-0.36, 0.027), "Venus": (-4.34, 0.013), "Mars": (-1.51, 0.016), "Jupiter": (-9.25, 0.014),
       "Saturn": (-9.0, 0.044), "Uranus": (-7.15, 0.001), "Neptune": (-6.90, 0.001)}
rad, deg = math.radians, math.degrees


def sind(x): return math.sin(rad(x))
def cosd(x): return math.cos(rad(x))


def day_number(t):
    """Days since 2000 Jan 0.0 UT (Schlyter's d)."""
    return (t.astimezone(dt.timezone.utc) - dt.datetime(1999, 12, 31, tzinfo=dt.timezone.utc)).total_seconds() / 86400


def obliquity(d): return 23.4393 - 3.563e-7 * d


def lst(t, lon):
    """Local sidereal time in degrees."""
    jd = day_number(t) + 2451543.5
    return (280.46061837 + 360.98564736629 * (jd - 2451545.0) + lon) % 360


def kepler(M, e):
    E = M + deg(e * sind(M) * (1 + e * cosd(M)))
    for _ in range(8):
        E -= (E - deg(e * sind(E)) - M) / (1 - e * cosd(E))
    return E


def orbit(N, i, w, a, e, M):
    """Heliocentric (or geocentric for the Moon) ecliptic x, y, z."""
    E = kepler(M % 360, e)
    xv, yv = a * (cosd(E) - e), a * math.sqrt(1 - e * e) * sind(E)
    v, r = deg(math.atan2(yv, xv)), math.hypot(xv, yv)
    return (r * (cosd(N) * cosd(v + w) - sind(N) * sind(v + w) * cosd(i)),
            r * (sind(N) * cosd(v + w) + cosd(N) * sind(v + w) * cosd(i)),
            r * sind(v + w) * sind(i))


def sun_ecl(d):
    """Sun's geocentric ecliptic x, y (AU), its longitude, and its mean anomaly and mean longitude."""
    w, e, M = 282.9404 + 4.70935e-5 * d, 0.016709 - 1.151e-9 * d, (356.0470 + 0.9856002585 * d) % 360
    x, y, _ = orbit(0, 0, w, 1.0, e, M)
    return x, y, deg(math.atan2(y, x)) % 360, M, (M + w) % 360


def ecl_to_eq(x, y, z, d):
    o = obliquity(d)
    ye, ze = y * cosd(o) - z * sind(o), y * sind(o) + z * cosd(o)
    return deg(math.atan2(ye, x)) % 360, deg(math.atan2(ze, math.hypot(x, ye))), math.sqrt(x * x + y * y + z * z)


def _perturb(name, lon, lat, d):
    Mj, Ms, Mu = (19.8950 + 0.0830853001 * d), (316.9670 + 0.0334442282 * d), (142.5905 + 0.011725806 * d)
    if name == "Jupiter":
        lon += (-0.332 * sind(2 * Mj - 5 * Ms - 67.6) - 0.056 * sind(2 * Mj - 2 * Ms + 21) + 0.042 * sind(3 * Mj - 5 * Ms + 21)
                - 0.036 * sind(Mj - 2 * Ms) + 0.022 * cosd(Mj - Ms) + 0.023 * sind(2 * Mj - 3 * Ms + 52) - 0.016 * sind(Mj - 5 * Ms - 69))
    elif name == "Saturn":
        lon += (0.812 * sind(2 * Mj - 5 * Ms - 67.6) - 0.229 * cosd(2 * Mj - 4 * Ms - 2) + 0.119 * sind(Mj - 2 * Ms - 3)
                + 0.046 * sind(2 * Mj - 6 * Ms - 69) + 0.014 * sind(Mj - 3 * Ms + 32))
        lat += -0.020 * cosd(2 * Mj - 4 * Ms - 2) + 0.018 * sind(2 * Mj - 6 * Ms - 49)
    elif name == "Uranus":
        lon += 0.040 * sind(Ms - 2 * Mu + 6) + 0.035 * sind(Ms - 3 * Mu + 33) - 0.015 * sind(Mj - Mu + 20)
    return lon, lat


def planet(name, d):
    """(ra, dec, distance AU, magnitude) of a planet, equinox of date."""
    el = ELEMENTS[name]
    N, i, w, a, e, M = (el[k] + el[k + 1] * d for k in range(0, 12, 2))
    x, y, z = orbit(N, i, w, a, e, M)
    r = math.sqrt(x * x + y * y + z * z)
    lon, lat = _perturb(name, deg(math.atan2(y, x)), deg(math.asin(z / r)), d)
    x, y, z = r * cosd(lon) * cosd(lat), r * sind(lon) * cosd(lat), r * sind(lat)
    xs, ys, *_ = sun_ecl(d)
    ra, dec, R = ecl_to_eq(x + xs, y + ys, z, d)
    s = math.hypot(xs, ys)
    fv = deg(math.acos(max(-1, min(1, (r * r + R * R - s * s) / (2 * r * R)))))
    m0, k = MAG[name]
    return ra, dec, R, m0 + 5 * math.log10(r * R) + k * fv


def sun(d):
    xs, ys, *_ = sun_ecl(d)
    return ecl_to_eq(xs, ys, 0.0, d)


def moon_ecl(d):
    """Moon's geocentric ecliptic longitude, latitude (degrees) and distance (Earth radii)."""
    N, i, w = 125.1228 - 0.0529538083 * d, 5.1454, 318.0634 + 0.1643573223 * d
    a, e, M = 60.2666, 0.054900, (115.3654 + 13.0649929509 * d) % 360
    x, y, z = orbit(N, i, w, a, e, M)
    r = math.sqrt(x * x + y * y + z * z)
    lon, lat = deg(math.atan2(y, x)), deg(math.asin(z / r))
    *_, Ms, Ls = sun_ecl(d)
    Lm = M + w + N
    D, F = Lm - Ls, Lm - N
    lon += (-1.274 * sind(M - 2 * D) + 0.658 * sind(2 * D) - 0.186 * sind(Ms) - 0.059 * sind(2 * M - 2 * D)
            - 0.057 * sind(M - 2 * D + Ms) + 0.053 * sind(M + 2 * D) + 0.046 * sind(2 * D - Ms) + 0.041 * sind(M - Ms)
            - 0.035 * sind(D) - 0.031 * sind(M + Ms) - 0.015 * sind(2 * F - 2 * D) + 0.011 * sind(M - 4 * D))
    lat += (-0.173 * sind(F - 2 * D) - 0.055 * sind(M - F - 2 * D) - 0.046 * sind(M + F - 2 * D)
            + 0.033 * sind(F + 2 * D) + 0.017 * sind(2 * M + F))
    r += -0.58 * cosd(M - 2 * D) - 0.46 * cosd(2 * D)
    return lon % 360, lat, r


def moon(d, lat_obs, lst_deg):
    """Topocentric (ra, dec, distance in Earth radii) of the Moon: its parallax is up to a degree."""
    lon, lat, r = moon_ecl(d)
    x, y, z = r * cosd(lon) * cosd(lat), r * sind(lon) * cosd(lat), r * sind(lat)
    o = obliquity(d)
    y, z = y * cosd(o) - z * sind(o), y * sind(o) + z * cosd(o)
    gclat = lat_obs - 0.1924 * sind(2 * lat_obs)
    rho = 0.99833 + 0.00167 * cosd(2 * lat_obs)
    x -= rho * cosd(gclat) * cosd(lst_deg); y -= rho * cosd(gclat) * sind(lst_deg); z -= rho * sind(gclat)
    return deg(math.atan2(y, x)) % 360, deg(math.atan2(z, math.hypot(x, y))), math.sqrt(x * x + y * y + z * z)


def moon_phase(d):
    """(illuminated fraction 0-1, waxing?, phase name)."""
    lon_m, *_ = moon_ecl(d)
    *_, lon_s, _, _ = sun_ecl(d)
    elong = (lon_m - lon_s) % 360
    frac = (1 - cosd(elong)) / 2
    waxing = elong < 180
    if frac < 0.03:
        name = "New moon"
    elif frac > 0.97:
        name = "Full moon"
    elif 0.45 <= frac <= 0.55:
        name = "First quarter" if waxing else "Last quarter"
    else:
        name = ("Waxing " if waxing else "Waning ") + ("crescent" if frac < 0.5 else "gibbous")
    return frac, waxing, name


def precess(ra_rad, dec_rad, d):
    """J2000 coordinates (numpy arrays, radians) to the equinox of date (Meeus 21.2)."""
    T = (d - 1.5) / 36525
    zeta, z, th = (np.radians(v / 3600) for v in (2306.2181 * T + 0.30188 * T * T, 2306.2181 * T + 1.09468 * T * T,
                                                  2004.3109 * T - 0.42665 * T * T))
    A = np.cos(dec_rad) * np.sin(ra_rad + zeta)
    B = np.cos(th) * np.cos(dec_rad) * np.cos(ra_rad + zeta) - np.sin(th) * np.sin(dec_rad)
    C = np.sin(th) * np.cos(dec_rad) * np.cos(ra_rad + zeta) + np.cos(th) * np.sin(dec_rad)
    return (np.arctan2(A, B) + z) % (2 * np.pi), np.arcsin(np.clip(C, -1, 1))


def altaz(ra, dec, lat, lst_deg):
    """Altitude and azimuth (from north, eastwards), degrees; works on floats or numpy arrays (degrees)."""
    ha = np.radians(lst_deg - ra)
    dec, la = np.radians(dec), np.radians(lat)
    alt = np.arcsin(np.clip(np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(ha), -1, 1))
    az = np.arctan2(-np.cos(dec) * np.sin(ha), np.sin(dec) * np.cos(la) - np.cos(dec) * np.sin(la) * np.cos(ha))
    return np.degrees(alt), np.degrees(az) % 360


def refract(alt):
    """Apparent altitude: add atmospheric refraction (Bennett), about half a degree at the horizon."""
    a = np.maximum(alt, -1.0)
    return alt + np.where(alt > -1, 1.02 / np.tan(np.radians(a + 10.3 / (a + 5.11))) / 60, 0)
