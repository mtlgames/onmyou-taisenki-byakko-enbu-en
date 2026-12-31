"""gfx.py: redraw the game's Japanese lettering in English from the player's own textures.

    python -X utf8 tools/gfx.py scan            index and decode every EBTX and LGTX texture of work/unpacked and the loose *.tx files
    python -X utf8 tools/gfx.py draw [GROUP ..] gfx/GROUP.tsv -> build/gfx/en/<hash>.png (all groups by default)
    python -X utf8 tools/gfx.py sheet GROUP [--zoom N] [--key K]   Japanese beside English, build/gfx/sheet_GROUP.png
    python -X utf8 tools/gfx.py check           exits 0 when every texture is classified and every redraw is current

gfx/GROUP.tsv, one row per label: texture, area, erase, style, text. Empty cells of texture repeat the row above.
  texture  NAME, or NAME@part-of-its-source-path when several textures share a name
  area     x,y,w,h or the four corners x,y,x,y,x,y,x,y of a tilted plate (top left, top right, bottom right, bottom left)
  erase    -             nothing
           clear         transparent; hole = the ellipse in the area; wipe = the colour of the texture's top left pixel
           paint:RRGGBB:RRGGBB   opaque, top to bottom; the area may be any convex polygon
           fill:RRGGBB   flat colour; fill:RRGGBB:RRGGBB runs from left to right (transparent pixels stay so)
           disk:RRGGBB:RRGGBB   ellipse, centre to edge
           blend:N       all but N px at the edges, painted from those edges
           dark:N light:N       paint over the ink (darker, lighter than N) with the colours around it; dark:N:G also
                                takes G px beyond the ink (2 by default), for letters with a halo
           far:RRGGBB:N         paint over what is further than N from this ground colour (near: what is closer)
           like:x,y,w,h         copy this part of the texture
  style    a key of STYLES, with /name=value changes (plate/cap=20/fill=ff0000)
  text     \\n breaks a line; empty = only erase
gfx/inventory.tsv gives every other texture's status: `none` (no Japanese) or `kept` (with the reason).
Outputs keep the texture's palette size, so tools/ebtx.py and tools/lgtx.py write them back without loss.
Nothing here is original art: build/ is not in git."""
import csv
import hashlib
import io
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import ebtx
import lgtx

ROOT = Path(__file__).resolve().parents[1]
SRC, SPEC, OUT = ROOT / "work/unpacked", ROOT / "gfx", ROOT / "build/gfx"
LOOSE = ROOT / "work/data/DATA"  # two textures (*.tx) are in no archive
JP, EN, INDEX = OUT / "jp", OUT / "en", OUT / "index.tsv"
FONTS = {"ui": "FiraSansCondensed-ExtraBold.ttf", "narrow": "FiraSansExtraCondensed-ExtraBold.ttf",
         "brush": "CaveatBrush-Regular.ttf", "bold": "Knewave-Regular.ttf", "anton": "Anton-Regular.ttf",
         "text": "FiraSansCondensed-Bold.ttf"}
SS = 4  # supersampling
DEFAULT = {"font": "ui", "fill": "101010", "fill2": "", "glow": "", "stroke": "", "stroke2": "", "shadow": "", "cap": 40.0,
           "room": 0.66, "wide": 0.92, "min": 0.72, "gap": 0.42, "align": "c", "turn": 0, "aspect": 1.0, "alpha": 255,
           "x": 0.0, "y": 0.0, "slant": 0.0}
STYLES = {
    "plate": {"room": 0.56, "wide": 0.90},
    "lit": {"room": 0.58, "wide": 0.92},
    "title": {"fill": "302a28", "cap": 30.0, "room": 0.6, "wide": 0.92},
    "white": {"fill": "e4e4e4"},
    "tab": {"fill": "c8c4c0", "shadow": "1:1:4a2818", "cap": 11.0, "room": 0.8, "wide": 0.92},
    "orb": {"font": "narrow", "room": 0.62, "wide": 0.92, "cap": 26.0, "min": 0.8},
    "big": {"fill": "000000", "stroke": "5:ffffff", "room": 0.74, "wide": 0.96, "cap": 92.0, "min": 0.6},
    "out": {"fill": "000000", "stroke": "2.5:ffffff", "room": 0.74, "wide": 0.97},
    "bold": {"font": "bold", "room": 0.74, "wide": 0.97},
    "credit": {"font": "text", "fill": "ffffff", "cap": 13.0, "room": 0.62, "wide": 1.0, "min": 0.6, "align": "l"},
    "brush": {"font": "brush", "fill": "ffffff", "room": 0.62, "wide": 0.96, "min": 0.7, "gap": 0.3},
    "move": {"font": "brush", "fill": "050505", "stroke": "3:ffffff", "aspect": 1.9, "room": 0.9, "wide": 1.0, "min": 0.74,
             "gap": 0.5, "cap": 100.0},
    "card": {"font": "brush", "fill": "000000", "room": 0.66, "wide": 0.78, "min": 0.7, "cap": 74.0},
}


# ---- textures ----

def _scan(path):
    buf, rows = path.read_bytes(), []
    for kind, mod, decode in (("EBTX", ebtx, ebtx.decode_ebtx), ("LGTX", lgtx, lgtx.decode_lgtx)):
        for at in mod.find_all(buf):
            info, img = decode(buf, at)
            key = hashlib.sha1(repr(img.size).encode() + img.tobytes()).hexdigest()[:12]
            png = JP / f"{key}.png"
            if not png.exists():
                data = io.BytesIO()
                img.save(data, "PNG")
                png.write_bytes(data.getvalue())
            rows.append((key, info["name"], kind, path.relative_to(SRC if SRC in path.parents else LOOSE).as_posix(),f"{at:#x}", *img.size, f"{info['psm']:#x}"))
    return rows


def scan():
    JP.mkdir(parents=True, exist_ok=True)
    files = sorted([p for p in SRC.rglob("*") if p.is_file()] + list(LOOSE.rglob("*.tx")),key=lambda p: -p.stat().st_size)
    with ProcessPoolExecutor(8) as pool:
        rows = sorted((r for part in pool.map(_scan, files) for r in part), key=lambda r: (r[3], int(r[4], 16)))
    INDEX.write_text("hash\tname\tkind\tsource\toffset\tw\th\tpsm\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows),
                     encoding="utf-8", newline="\n")
    print(f"{len(rows)} textures, {len({r[0] for r in rows})} different")


@lru_cache(None)
def index():
    if not INDEX.exists():
        scan()
    return read(INDEX)


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]


@lru_cache(None)
def find(key):
    """The hashes of the textures a spec row names: one, or the copies that differ only in the source named."""
    name, _, part = key.partition("@")
    hits = {r["hash"] for r in index() if name in (r["name"], r["name"].rsplit(".", 1)[0], r["hash"]) and part in r["source"]}
    if len(hits) != 1:
        sys.exit(f"{key}: {len(hits)} different textures")
    return hits.pop()


# ---- drawing ----

def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def corners(area):
    n = [float(v) for v in area.split(",")]
    if len(n) == 4:
        x, y, w, h = n
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    if len(n) < 6 or len(n) % 2:
        raise ValueError(f"area {area}")
    return list(zip(n[::2], n[1::2]))


def bounds(quad, size):
    xs, ys = zip(*quad)
    return max(0, int(min(xs))), max(0, int(min(ys))), min(size[0], int(-(-max(xs) // 1))), min(size[1], int(-(-max(ys) // 1)))


def inside(quad, box):
    """Mask of the pixels whose centre is in the quad, for the box's part of the texture."""
    x0, y0, x1, y1 = box
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    ok = np.ones(xx.shape, bool)
    for (ax, ay), (bx, by) in zip(quad, quad[1:] + quad[:1]):
        ok &= (bx - ax) * (yy - ay) - (by - ay) * (xx - ax) >= -1e-6
    return ok


def grow(mask, n=1):
    for _ in range(n):
        m = np.pad(mask, 1)
        mask = m[1:-1, 1:-1] | m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]
    return mask


def blend_over(px, ink, area):
    """Replace the pixels in `ink` with a smooth blend of the other pixels of `area` (both masks of the crop px)."""
    known = (area & ~ink).astype(float)
    if not known.any():
        raise ValueError("nothing left to paint with")
    out, todo = px.copy(), ink & area
    for radius in (1, 2, 4, 8, 16, 32, 64):
        weight = _box(known, radius)
        # relative to the area: far less than the box is inside a small plate. The last radius takes what is left.
        ok = todo & (weight > (0.08 * _box(area.astype(float), radius) if radius < 64 else 1e-9))
        if ok.any():
            for c in range(px.shape[2]):
                out[..., c][ok] = (_box(px[..., c] * known, radius) / np.maximum(weight, 1e-9))[ok]
        todo &= ~ok
        if not todo.any():
            break
    if todo.any():
        raise ValueError("ink left unpainted")
    # soften the seams between radii
    soft = np.dstack([_box(out[..., c] * area, 2) / np.maximum(_box(area.astype(float), 2), 1e-9) for c in range(px.shape[2])])
    out[ink & area] = soft[ink & area]
    return out


def _box(a, r):
    """Box blur with zeros outside, two passes."""
    for _ in range(2):
        for axis in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == axis else (0, 0) for i in (0, 1)]), axis=axis)
            n = a.shape[axis]
            a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis) - np.take(c, range(0, n), axis)) / (2 * r + 1)
    return a


def specks(mask, limit):
    """The connected parts of a mask that have at most `limit` pixels."""
    left, out = set(zip(*map(np.ndarray.tolist, np.nonzero(mask)))), np.zeros(mask.shape, bool)
    while left:
        part, edge = [], [left.pop()]
        while edge:
            y, x = edge.pop()
            part.append((y, x))
            near = {(y + j, x + i) for j in (-1, 0, 1) for i in (-1, 0, 1)} & left
            left -= near
            edge += near
        if len(part) <= limit:
            out[tuple(zip(*part))] = True
    return out


def despeck(img, quad, kind, level):
    """A tilted area cuts the plate's border: paint over the crumbs it leaves on its edge."""
    x0, y0, x1, y1 = bounds(quad, img.size)
    box = (max(0, x0 - 3), max(0, y0 - 3), min(img.width, x1 + 3), min(img.height, y1 + 3))
    px = np.asarray(img.crop(box), float).copy()
    near = grow(inside(quad, box), 2)
    lum = px[..., :3] @ [0.299, 0.587, 0.114]
    ink = (lum < level if kind == "dark" else lum > level) & (px[..., 3] > 0)
    crumbs = specks(ink, 16) & near
    if crumbs.any():
        px = blend_over(px, grow(crumbs) & near & ~(ink & ~crumbs), near & ~(ink & ~crumbs))
        img.paste(Image.fromarray(np.clip(px + 0.5, 0, 255).astype(np.uint8), "RGBA"), box[:2])


def erase(img, quad, how):
    if how == "-":
        return
    kind, _, rest = how.partition(":")
    box = bounds(quad, img.size)
    px = np.asarray(img.crop(box), float).copy()
    area = inside(quad, box)
    h, w = area.shape
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    if kind == "clear":
        px[area] = 0
    elif kind == "wipe":
        px[area] = img.getpixel((0, 0))
    elif kind == "paint":
        a, _, b = rest.partition(":")
        t = np.linspace(0, 1, h)[:, None, None]
        flat = np.dstack([np.array(rgb(a)) * (1 - t) + np.array(rgb(b or a)) * t] * 1).repeat(w, 1)
        m = Image.new("L", (w * SS, h * SS), 0)
        ImageDraw.Draw(m).polygon([((x - box[0]) * SS, (y - box[1]) * SS) for x, y in quad], fill=255)
        m = np.asarray(m.reduce(SS), float)[..., None] / 255
        alpha = m + px[..., 3:] / 255 * (1 - m)
        px[..., :3] = (flat * m + px[..., :3] * px[..., 3:] / 255 * (1 - m)) / np.maximum(alpha, 1e-9)
        px[..., 3:] = alpha * 255
    elif kind == "hole":
        px[r <= 1] = 0
    elif kind == "fill":
        a, _, b = rest.partition(":")
        t = np.linspace(0, 1, w)[None, :, None]
        area &= px[..., 3] > 0
        px[area, :3] = (np.array(rgb(a)) * (1 - t) + np.array(rgb(b or a)) * t).repeat(h, 0)[area]
    elif kind == "disk":
        a, b = rest.split(":")
        t = np.clip(r, 0, 1)[..., None]
        area = (r <= 1) & (px[..., 3] > 0)
        px[area, :3] = (np.array(rgb(a)) * (1 - t) + np.array(rgb(b)) * t)[area]
    elif kind == "blend":
        n = int(rest)
        ink = np.zeros_like(area)
        ink[n:h - n, n:w - n] = True
        px = blend_over(px, ink, area)
    elif kind in ("dark", "light", "far", "near"):
        lum = px[..., :3] @ [0.299, 0.587, 0.114]
        if kind in ("far", "near"):
            c, n = rest.split(":")
            ink = (np.abs(px[..., :3] - rgb(c)).max(2) > float(n)) == (kind == "far")
        else:
            rest, _, more = rest.partition(":")
            ink = lum < float(rest) if kind == "dark" else lum > float(rest)
        px = blend_over(px, grow(ink & area, int(more or 2) if kind in ("dark", "light") else 2) & area, area)
    elif kind == "like":
        x, y, sw, sh = map(int, rest.split(","))
        px = np.asarray(img.crop((x, y, x + abs(sw), y + sh)).resize((w, h), Image.LANCZOS), float)
        px = px[:, ::-1] if sw < 0 else px  # a negative width mirrors it
    else:
        raise ValueError(f"erase {how}")
    img.paste(Image.fromarray(np.clip(px + 0.5, 0, 255).astype(np.uint8), "RGBA"), box[:2])
    if kind in ("dark", "light") and any(a[1] != b[1] for a, b in (quad[:2], quad[2:])):
        despeck(img, quad, kind, float(rest))


def style_of(text):
    name, *edits = text.split("/")
    st = {**DEFAULT, **STYLES[name]}
    for e in edits:
        k, _, v = e.partition("=")
        if k not in DEFAULT:
            raise ValueError(f"style {text}: {k}")
        st[k] = type(DEFAULT[k])(v)
    return st


@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / FONTS[name]), size)


def lettering(text, w, h, st):
    """The text as an RGBA image of w x h px at SS times that size, plus its horizontal squeeze and cap height."""
    if st["turn"] in (90, 270):
        out, squeeze, cap = lettering(text, h, w, {**st, "turn": 0})
        return out.rotate(st["turn"], expand=True), squeeze, cap
    lines = text.split("\\n")
    strokes = [(float(n) * SS, rgb(c)) for n, c in (s.split(":") for s in (st["stroke2"], st["stroke"]) if s)]
    edge = max([n for n, _ in strokes], default=0)
    W, H = w * SS, h * SS
    probe = font(st["font"], 400)
    cap_of = -probe.getbbox("H", anchor="ls")[1] / 400
    rows = len(lines) + (len(lines) - 1) * st["gap"]
    cap = min(st["cap"] * SS, (H * st["room"] if len(lines) == 1 else H * min(0.94, st["room"] * 1.3) - 2 * edge) / rows)
    need = max(probe.getlength(s) for s in lines) / 400 / cap_of * st["aspect"] ** -1 or 1
    room = W * st["wide"] - 2 * edge
    # `aspect` = how much wider than tall the game shows a pixel; the letters are drawn that much narrower
    squeeze = min(1.0, room / (need * cap))
    if squeeze < st["min"]:
        cap, squeeze = cap * squeeze / st["min"], st["min"]
    size = max(1, round(cap / cap_of))
    f, xs = font(st["font"], size), squeeze / st["aspect"]
    drop = max(-min(0, -f.getbbox(s, anchor="ls")[3]) for s in lines[-1:])
    step = cap * (1 + st["gap"])
    pad = int(edge + size)
    lw = int(max(f.getlength(s) for s in lines)) + 2 * pad
    lh = int(step * (len(lines) - 1) + cap) + 2 * pad

    def mask(grown):
        """Letter mask grown by `grown` px on the output, squeezed after drawing."""
        m = Image.new("L", (lw, lh), 0)
        d = ImageDraw.Draw(m)
        for i, s in enumerate(lines):
            x = {"c": lw / 2, "l": pad, "r": lw - pad}[st["align"]]
            d.text((x, pad + cap + i * step), s, font=f, fill=255, anchor={"c": "ms", "l": "ls", "r": "rs"}[st["align"]])
        if st["slant"]:
            m = m.transform(m.size, Image.AFFINE, (1, st["slant"], -st["slant"] * lh / 2, 0, 1, 0), Image.BICUBIC)
        m = m.resize((max(1, round(lw * xs)), lh), Image.LANCZOS)
        full = Image.new("L", (round(W), round(H)), 0)
        x = {"c": (W - m.width) / 2, "l": W * (1 - st["wide"]) / 2 - pad * xs + edge,
             "r": W - m.width - W * (1 - st["wide"]) / 2 + pad * xs - edge}[st["align"]]
        block = step * (len(lines) - 1) + cap
        full.paste(m, (round(x + st["x"] * SS), round((H - block) / 2 - pad - drop * 0.35 + st["y"] * SS)))
        for i in range(round(grown)):  # a round pen: square and cross steps in turn
            if i % 2:
                full = full.filter(ImageFilter.MaxFilter(3))
            else:
                a = np.pad(np.asarray(full), 1)
                full = Image.fromarray(np.maximum.reduce(
                    [a[1:-1, 1:-1], a[:-2, 1:-1], a[2:, 1:-1], a[1:-1, :-2], a[1:-1, 2:]]), "L")
        return full

    out = Image.new("RGBA", (round(W), round(H)), (0, 0, 0, 0))

    def lay(m, colour, colour2=None, centre=None):
        a = np.zeros((m.height, m.width, 4), np.uint8)
        if colour2:
            t = np.linspace(0, 1, m.height)[:, None, None]
            t = np.clip((t - 0.5) * m.height / max(block_h, 1) + 0.5, 0, 1)
            a[..., :3] = np.array(colour) * (1 - t) + np.array(colour2) * t
        else:
            a[..., :3] = colour
        if centre:
            yy, xx = np.mgrid[0:m.height, 0:m.width]
            t = np.clip(np.hypot((xx - m.width / 2) / (m.width / 2), (yy - m.height / 2) / (m.height / 2)), 0, 1)[..., None]
            a[..., :3] = np.array(centre) * (1 - t) + a[..., :3] * t
        a[..., 3] = np.asarray(m, float) * st["alpha"] / 255
        out.alpha_composite(Image.fromarray(a, "RGBA"))

    block_h = step * (len(lines) - 1) + cap
    core = mask(0)
    if st["shadow"]:
        dx, dy, c = st["shadow"].split(":")
        moved = Image.new("L", core.size, 0)
        moved.paste(mask(edge), (round(float(dx) * SS), round(float(dy) * SS)))
        lay(moved, rgb(c))
    for n, c in strokes:
        lay(mask(n), c)
    lay(core, rgb(st["fill"]), rgb(st["fill2"]) if st["fill2"] else None, rgb(st["glow"]) if st["glow"] else None)
    return out, squeeze, cap / SS


def warp(quad, box, size):
    """PIL perspective coefficients: output pixel (SS times the box) -> point in the flat lettering of `size`."""
    w, h = size
    a, b = [], []
    for (x, y), (u, v) in zip(quad, ((0, 0), (w, 0), (w, h), (0, h))):
        x, y = (x - box[0]) * SS, (y - box[1]) * SS
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    return np.linalg.solve(np.array(a, float), np.array(b, float))


def write(img, quad, style, text):
    st = style_of(style)
    side = [np.hypot(quad[i][0] - quad[j][0], quad[i][1] - quad[j][1]) for i, j in ((0, 1), (3, 2), (0, 3), (1, 2))]
    flat, squeeze, cap = lettering(text, (side[0] + side[1]) / 2, (side[2] + side[3]) / 2, st)
    box = bounds(quad, img.size)
    size = ((box[2] - box[0]) * SS, (box[3] - box[1]) * SS)
    # premultiplied, so the edges take no colour from transparent pixels
    drawn = flat.transform(size, Image.PERSPECTIVE, warp(quad, box, flat.size), Image.BICUBIC).convert("RGBa").reduce(SS)
    part = img.crop(box)
    base = np.asarray(part, float)
    top = np.asarray(drawn, float)
    keep = 1 - top[..., 3:] / 255
    alpha = top[..., 3:] + base[..., 3:] * keep
    colour = (top[..., :3] + base[..., :3] * base[..., 3:] / 255 * keep) / np.maximum(alpha / 255, 1e-9)
    done = np.where(top[..., 3:] > 0, np.dstack([colour, alpha]), base)
    img.paste(Image.fromarray(np.uint8(np.clip(done + 0.5, 0, 255)), "RGBA"), box[:2])
    return squeeze, cap


# ---- palettes ----

def quantize(new, old, colours):
    """`new` in at most `colours` RGBA values; pixels equal to `old` keep their exact colour."""
    a, b = np.asarray(new, np.uint8), np.asarray(old, np.uint8)
    # the game's alpha has 128 steps
    a = a.copy()
    alpha = (a[..., 3].astype(int) * 128 + 127) // 255
    a[..., 3] = np.where(alpha >= 128, 255, (alpha * 255 + 64) // 128)
    a[a[..., 3] == 0] = 0
    same = (a == b).all(2) | ((a[..., 3] == 0) & (b[..., 3] == 0))
    a[same] = b[same]
    if len(np.unique(a.reshape(-1, 4), axis=0)) <= colours:
        return Image.fromarray(a, "RGBA")
    fixed = np.unique(b[same].reshape(-1, 4), axis=0).astype(float) if same.any() else np.zeros((0, 4))
    px, count = np.unique(a[~same].reshape(-1, 4), axis=0, return_counts=True)
    px = px.astype(float)

    def flat(c):  # distance on what is seen: colour weighs as much as it is opaque
        return np.hstack([c[:, :3] * c[:, 3:] / 255, c[:, 3:]])
    seen, taken = flat(px), flat(fixed)

    def nearest(centres):
        d = np.full(len(seen), np.inf)
        at = np.zeros(len(seen), int)
        for i in range(0, len(centres), 32):
            m = ((seen[:, None] - centres[None, i:i + 32]) ** 2).sum(2)
            j = m.argmin(1)
            better = m[np.arange(len(seen)), j] < d
            d[better], at[better] = m[np.arange(len(seen)), j][better], (i + j)[better]
        return d, at
    centres, free = taken, colours - len(fixed)
    if free < 0:
        raise ValueError("the untouched part alone has too many colours")
    for _ in range(free):  # farthest weighted colour first, then a few k-means rounds
        d = nearest(centres)[0] if len(centres) else np.full(len(seen), 1.0)
        i = (d * np.sqrt(count)).argmax()
        if d[i] <= 0:
            break
        centres = np.vstack([centres, seen[i]])
    for _ in range(6):
        _, at = nearest(centres)
        for c in range(len(taken), len(centres)):
            m = at == c
            if m.any():
                centres[c] = np.average(seen[m], axis=0, weights=count[m])
    _, at = nearest(centres)
    alpha = (np.round(centres[:, 3:]).astype(int) * 128 + 127) // 255
    alpha = np.where(alpha >= 128, 255, (alpha * 255 + 64) // 128)
    palette = np.hstack([np.clip(centres[:, :3] * 255 / np.maximum(centres[:, 3:], 1), 0, 255), alpha])
    palette[:len(fixed)] = fixed
    palette = np.uint8(np.round(palette))
    table = {tuple(p): palette[i] for p, i in zip(np.uint8(px).tolist(), at)}
    flat_a = a.reshape(-1, 4)
    flat_a[~same.reshape(-1)] = [table[tuple(p)] for p in flat_a[~same.reshape(-1)].tolist()]
    return Image.fromarray(flat_a.reshape(a.shape), "RGBA")


# ---- groups ----

def rows_of(group):
    out, key = [], ""
    for n, line in enumerate((SPEC / f"{group}.tsv").read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        cells = line.split("\t") + [""] * 5
        key = cells[0] or key
        if bool(cells[3]) != bool(cells[4]):
            sys.exit(f"{group}.tsv line {n}: a style needs a text and a text a style (a lost tab?)")
        out.append((n, key, *cells[1:5]))
    return out


def groups():
    return sorted(p.stem for p in SPEC.glob("*.tsv") if p.stem != "inventory")


def inputs_hash():
    """SHA-256 fingerprint of tools/gfx.py, all drawing specs (gfx/*.tsv except inventory), and the fonts."""
    h = hashlib.sha256()
    h.update(Path(__file__).read_bytes())
    for g in groups():
        p = SPEC / f"{g}.tsv"
        h.update(f"\0spec:{p.name}\0".encode("utf-8"))
        h.update(p.read_bytes())
    for name in sorted(set(FONTS.values())):
        p = ROOT / "fonts" / name
        h.update(f"\0font:{name}\0".encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()


def draw_one(job):
    key, rows, psm, jp_dir, en_dir = job
    old = Image.open(jp_dir / f"{key}.png").convert("RGBA")
    new, notes = old.copy(), []
    for n, name, area, how, style, text in rows:
        try:
            quad = corners(area)
            erase(new, quad, how or "-")
            if text:
                squeeze, cap = write(new, quad, style, text)
                if cap < 8:
                    notes.append(f"{name}:{n}: small: cap {cap:.1f} px, {squeeze:.2f} wide: {text}")
        except Exception as e:
            raise ValueError(f"{name} line {n}: {e}") from e
    if psm in ("0x13", "0x14"):
        new = quantize(new, old, 256 if psm == "0x13" else 16)
    en_dir.mkdir(parents=True, exist_ok=True)
    new.save(en_dir / f"{key}.png")
    return notes


def by_texture(names):
    """{hash: every spec row for it} of the textures these groups touch; two groups can share a texture."""
    jobs, wanted = {}, set()
    for g in groups():
        for row in rows_of(g):
            key = find(row[1])
            jobs.setdefault(key, []).append(row)
            if g in names:
                wanted.add(key)
    return {k: v for k, v in jobs.items() if k in wanted}


def draw(names):
    psm = {r["hash"]: r["psm"] for r in index()}
    jobs = by_texture(names or groups())
    items = [(k, rows, psm[k], JP, EN) for k, rows in jobs.items()]
    if len(items) <= 1:
        notes = [n for it in items for n in draw_one(it)]
    else:
        with ProcessPoolExecutor(5) as pool:  # more ran out of memory on a busy PC
            notes = [n for part in pool.map(draw_one, items) for n in part]
    if not names:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "draw.sha256").write_text(inputs_hash() + "\n", encoding="ascii", newline="\n")
    print("\n".join(notes))
    print(f"{len(jobs)} textures drawn")


def sheet(group, zoom=1, only=""):
    pairs = []
    for key, rows in by_texture([group]).items():
        if only and only not in rows[0][1]:
            continue
        a, b = (Image.open(d / f"{key}.png").convert("RGBA") for d in (JP, EN))
        box = Image.fromarray((np.asarray(a) != np.asarray(b)).any(2)).getbbox() or (0, 0, *a.size)
        box = (max(0, box[0] - 8), max(0, box[1] - 8), min(a.width, box[2] + 8), min(a.height, box[3] + 8))
        for im in (a, b):
            g = Image.new("RGBA", a.size, (90, 120, 100, 255))
            g.alpha_composite(im)
            g = g.crop(box)
            pairs.append((rows[0][1], g.resize((int(g.width * zoom), int(g.height * zoom)), Image.LANCZOS if zoom % 1 else 0)))
    width, x, y, tall, spots = 1900, 0, 0, 0, []
    for i in range(0, len(pairs), 2):
        w, h = pairs[i][1].width * 2 + 16, pairs[i][1].height + 18
        if x and x + w > width:
            x, y, tall = 0, y + tall, 0
        spots.append((x, y))
        x, tall = x + w, max(tall, h)
    out = Image.new("RGB", (width, y + tall))
    d = ImageDraw.Draw(out)
    for i, (x, y) in enumerate(spots):
        d.text((x, y), pairs[2 * i][0], fill=(255, 255, 0))
        out.paste(pairs[2 * i][1].convert("RGB"), (x, y + 12))
        out.paste(pairs[2 * i + 1][1].convert("RGB"), (x + pairs[2 * i][1].width + 4, y + 12))
    path = OUT / f"sheet_{group}.png"
    out.save(path)
    print(path, out.size)


def check():
    """Every texture on the disc is redrawn or classified, and every redraw is what the specs give today."""
    bad, jobs = [], by_texture(groups())
    listed = {r["hash"]: r for r in read(SPEC / "inventory.tsv")}
    seen = {}
    for r in index():
        seen.setdefault(r["hash"], r)
    for key, r in seen.items():
        if (key in jobs) + (key in listed) != 1:
            bad.append(f"{r['name']} {key} ({r['source']}): {'in a group and in the inventory' if key in jobs else 'not classified'}")
    for key, r in listed.items():
        if key not in seen or r["status"] not in ("none", "kept") or r["status"] == "kept" and not r["note"]:
            bad.append(f"inventory {key} {r['name']}: unknown texture, bad status or kept without a reason")
    draw([])
    for key in jobs:
        a, b = (np.asarray(Image.open(d / f"{key}.png").convert("RGBA")) for d in (JP, EN))
        if a.shape != b.shape or (a == b).all():
            bad.append(f"{key}: not redrawn")
        limit = {"0x13": 256, "0x14": 16}.get(seen[key]["psm"])
        if limit and len(np.unique(b.reshape(-1, 4), axis=0)) > limit:
            bad.append(f"{key}: more than {limit} colours")
    copies = sum(r["hash"] in jobs for r in index())
    kept = [r for r in listed.values() if r["status"] == "kept"]
    print("\n".join(bad))
    print(f"graphics: {len(seen)} different textures, {len(jobs)} redrawn ({copies} copies on the disc), {len(kept)} kept, {len(bad)} problems")
    return 1 if bad else 0


def main(argv):
    cmd, rest = (argv or ["-h"])[0], argv[1:]
    if cmd == "scan":
        scan()
    elif cmd == "draw":
        draw(rest)
    elif cmd == "sheet":
        opts = dict(zip(rest[1::2], rest[2::2]))
        sheet(rest[0], float(opts.get("--zoom", 1)), opts.get("--key", ""))
    elif cmd == "check":
        return check()
    else:
        sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
