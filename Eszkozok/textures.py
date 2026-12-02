#!/usr/bin/env python3
"""Csillagrév – csempézhető textúrák generálása (színkép + normal map).

Használat:  python3 textures.py <kimeneti_mappa>
Minden kép 512x512, periodikus (varrat nélkül ismételhető). A színképek
semleges/világos alaptónusúak: a végső színt a Unity-anyag színe adja.
"""
import sys
import os
import numpy as np
from PIL import Image

N = 512
RNG = np.random.default_rng(20261202)


# ---------------------------------------------------------------- alapok
def periodic_noise(cells, octaves=4, persistence=0.5, seed=None):
    """Periodikus érték-zaj [0,1], bicubic helyett smoothstep interpolációval."""
    rng = np.random.default_rng(seed) if seed is not None else RNG
    out = np.zeros((N, N))
    amp, total = 1.0, 0.0
    for o in range(octaves):
        c = cells * (2 ** o)
        grid = rng.random((c, c))
        xs = np.arange(N) * c / N
        i0 = np.floor(xs).astype(int)
        f = xs - i0
        f = f * f * (3 - 2 * f)
        i1 = (i0 + 1) % c
        i0 = i0 % c
        # sorok, majd oszlopok interpolálása
        a = grid[i0][:, i0]
        b = grid[i0][:, i1]
        cc = grid[i1][:, i0]
        d = grid[i1][:, i1]
        fx = f[None, :]
        fy = f[:, None]
        top = a + (b - a) * fx
        bot = cc + (d - cc) * fx
        out += amp * (top + (bot - top) * fy)
        total += amp
        amp *= persistence
    return out / total


def normal_from_height(h, strength=4.0):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    # képsor lefelé nő, a textúra v felfelé: dy előjelét megfordítjuk
    n = np.dstack([-dx, dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)


def save(outdir, name, rgb, height, strength):
    rgb = np.clip(rgb, 0, 1)
    Image.fromarray((rgb * 255).astype(np.uint8), "RGB").save(
        os.path.join(outdir, f"T_{name}.png"))
    Image.fromarray(normal_from_height(height, strength), "RGB").save(
        os.path.join(outdir, f"T_{name}_N.png"))
    print("kész:", name)


def tint(gray, color):
    return gray[..., None] * np.array(color)[None, None, :]


def periodic_voronoi(npts, seed):
    """F1, F2 távolság és cellaindex periodikus Voronoi-mintához."""
    rng = np.random.default_rng(seed)
    pts = rng.random((npts, 2)) * N
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    f1 = np.full((N, N), 1e9, np.float32)
    f2 = np.full((N, N), 1e9, np.float32)
    idx = np.zeros((N, N), np.int32)
    for i, (px, py) in enumerate(pts):
        ddx = np.abs(xx - px)
        ddx = np.minimum(ddx, N - ddx)
        ddy = np.abs(yy - py)
        ddy = np.minimum(ddy, N - ddy)
        d = np.sqrt(ddx * ddx + ddy * ddy)
        closer = d < f1
        f2 = np.where(closer, f1, np.minimum(f2, d))
        idx = np.where(closer, i, idx)
        f1 = np.where(closer, d, f1)
    return f1, f2, idx


# ---------------------------------------------------------------- anyagok
def plaster(outdir):
    n1 = periodic_noise(4, 5, 0.55)
    n2 = periodic_noise(32, 3, 0.5)
    g = 0.86 + (n1 - 0.5) * 0.16 + (n2 - 0.5) * 0.08
    h = n1 * 0.6 + n2 * 0.4
    save(outdir, "Plaster", tint(g, (1, 1, 1)), h, 2.0)


def stone(outdir):
    rows = 8
    rh = N // rows
    gray = np.zeros((N, N))
    height = np.zeros((N, N))
    noise = periodic_noise(16, 4)
    rng = np.random.default_rng(7)
    for r in range(rows):
        x = rng.integers(0, 40)
        y0 = r * rh
        while x < N + 40:
            w = int(rng.integers(55, 110))
            shade = 0.72 + rng.random() * 0.22
            xs = np.arange(x, x + w) % N
            ys = np.arange(y0, y0 + rh)
            sub_y, sub_x = np.meshgrid(ys, xs, indexing="ij")
            # kőtömb: lekerekített szélek
            ly = (sub_y - y0) / rh
            lx = (np.arange(w)[None, :] / w)
            edge = np.minimum(np.minimum(ly, 1 - ly) * rh, np.minimum(lx, 1 - lx) * w)
            hh = np.clip(edge / 7.0, 0, 1)
            gray[sub_y, sub_x] = shade * (0.35 + 0.65 * hh)
            height[sub_y, sub_x] = hh
            x += w
    gray = gray * (0.85 + noise * 0.3)
    height = height * 0.8 + noise * 0.2
    save(outdir, "Stone", tint(gray, (1, 0.97, 0.92)), height, 5.0)


def roof_tiles(outdir):
    rows, cols = 8, 8
    rh, cw = N // rows, N // cols
    yy, xx = np.mgrid[0:N, 0:N]
    row = yy // rh
    off = (row % 2) * (cw // 2)
    lx = ((xx + off) % cw) / cw
    ly = (yy % rh) / rh  # 0 = sor teteje, 1 = sor alja
    # hornyolt cserép: keresztirányú ív, lefelé világosodó
    curve = np.sin(lx * np.pi) ** 0.7
    overlap = np.clip((1 - ly) * 6, 0, 1)  # a sor tetején a felette lévő árnyéka
    height = curve * 0.7 + ly * 0.3
    height = height * overlap
    rng = np.random.default_rng(11)
    tile_id = (row * cols + ((xx + off) // cw) % cols)
    var = rng.random(rows * cols)[tile_id] * 0.18
    noise = periodic_noise(24, 3)
    g = (0.55 + curve * 0.35 + ly * 0.12 - var) * (0.35 + 0.65 * overlap)
    g = g * (0.9 + noise * 0.2)
    save(outdir, "RoofTiles", tint(g, (1, 1, 1)), height, 6.0)


def cobble(outdir):
    f1, f2, idx = periodic_voronoi(140, 3)
    edge = np.clip((f2 - f1) / 6.0, 0, 1)
    dome = np.clip(1 - f1 / 26.0, 0, 1)
    rng = np.random.default_rng(5)
    shade = 0.6 + rng.random(140)[idx] * 0.35
    noise = periodic_noise(32, 3)
    g = shade * (0.25 + 0.75 * edge) * (0.85 + noise * 0.3)
    h = edge ** 0.5 * (0.6 + dome * 0.4)
    save(outdir, "Cobble", tint(g, (1, 0.98, 0.94)), h, 5.0)


def wood(outdir):
    planks = 8
    pw = N // planks
    yy, xx = np.mgrid[0:N, 0:N]
    rng = np.random.default_rng(9)
    pid = xx // pw
    lx = (xx % pw) / pw
    # hosszanti erezet: x-ben sűrű, y-ban ritka zaj
    grain = periodic_noise(4, 4)
    streak = np.sin(xx * (2 * np.pi * 48 / N) + grain * 18) * 0.5 + 0.5
    shade = 0.65 + rng.random(planks)[pid] * 0.3
    gap = np.clip(np.minimum(lx, 1 - lx) * pw / 2.5, 0, 1)
    g = shade * (0.8 + streak * 0.2) * (0.3 + 0.7 * gap)
    h = gap * (0.8 + streak * 0.2)
    save(outdir, "Wood", tint(g, (1, 1, 1)), h, 3.0)


def grass(outdir):
    n1 = periodic_noise(6, 5, 0.6)
    n2 = periodic_noise(64, 2)
    g = 0.7 + (n1 - 0.5) * 0.5 + (n2 - 0.5) * 0.25
    save(outdir, "Grass", tint(g, (1, 1, 1)), n1 * 0.5 + n2 * 0.5, 2.0)


def dirt(outdir):
    n1 = periodic_noise(5, 5, 0.55)
    n2 = periodic_noise(48, 3)
    f1, f2, _ = periodic_voronoi(60, 21)
    pebbles = np.clip(1 - f1 / 6.0, 0, 1)
    g = 0.72 + (n1 - 0.5) * 0.35 + (n2 - 0.5) * 0.15 + pebbles * 0.12
    save(outdir, "Dirt", tint(g, (1, 1, 1)), n1 * 0.5 + pebbles * 0.5, 3.0)


def copper(outdir):
    n1 = periodic_noise(6, 5, 0.6)
    n2 = periodic_noise(40, 3)
    g = 0.75 + (n1 - 0.5) * 0.4 + (n2 - 0.5) * 0.15
    save(outdir, "Copper", tint(g, (1, 1, 1)), n1, 2.0)


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    for f in (plaster, stone, roof_tiles, cobble, wood, grass, dirt, copper):
        f(outdir)


if __name__ == "__main__":
    main()
