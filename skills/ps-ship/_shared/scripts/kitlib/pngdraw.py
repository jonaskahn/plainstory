"""Draw one of the kit's own SVG pictures as a PNG with Pillow, when no SVG program is there.

Chat apps and small sandboxes seldom have a program that turns an SVG into a PNG, but most have
Pillow. This is no general SVG reader: it knows the shapes, the style rules and the line heads
the drawing engine writes (rect, circle, line, polygon, path and text, in groups, with markers and
one pattern) and refuses anything else, so a picture is right or not made at all. It takes the
text `raster.printable` returns, where the theme is already resolved to plain light colours.
"""

from __future__ import annotations

import importlib.util
import math
import os
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

# Shapes are drawn larger and shrunk, which smooths their edges. A big picture is enlarged less.
SMOOTH = 3
MAX_PIXELS = 60_000_000
CURVE_STEPS = 16


class CannotDraw(ValueError):
    """The picture uses something this module does not draw, or no font has its letters."""


def available() -> bool:
    return importlib.util.find_spec("PIL") is not None


# ---- style --------------------------------------------------------------------------------------

_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
_COMPOUND = re.compile(r"^([a-z]*)((?:\.[\w-]+)*)$")
# What a child takes from the group around it.
_INHERITED = (
    "fill",
    "stroke",
    "stroke-width",
    "stroke-linecap",
    "stroke-linejoin",
    "stroke-dasharray",
    "fill-opacity",
    "stroke-opacity",
    "paint-order",
    "font-size",
    "font-weight",
    "font-family",
    "text-anchor",
)
_KNOWN = {*_INHERITED, "opacity", "display"}


def _selector(text: str):
    """[(element, {classes}), …] from outer to inner; None for one that is not used here."""
    parts = []
    for word in text.split():
        match = _COMPOUND.match(word)
        if match is None:
            return None
        parts.append((match.group(1), frozenset(match.group(2).split(".")[1:])))
    return parts


def rules(css: str) -> list[tuple[tuple[int, int, int], list, dict[str, str]]]:
    """The style rules that can touch a shape, weakest first."""
    found = []
    for order, match in enumerate(_RULE.finditer(_COMMENT.sub("", css))):
        said = {}
        for line in match.group(2).split(";"):
            key, _, value = line.partition(":")
            if key.strip() in _KNOWN:
                said[key.strip()] = value.replace("!important", "").strip()
        for text in match.group(1).split(",") if said else []:
            parts = _selector(text.strip())
            if parts:
                weight = (sum(len(c) for _, c in parts), sum(bool(e) for e, _ in parts), order)
                found.append((weight, parts, said))
    return sorted(found, key=lambda rule: rule[0])


def _matches(parts, chain) -> bool:
    """True when the last part fits the element and the others fit elements around it, in order."""

    def fits(part, node) -> bool:
        return (not part[0] or part[0] == node[0]) and part[1] <= node[1]

    if not fits(parts[-1], chain[-1]):
        return False
    wanted = list(parts[:-1])
    for node in reversed(chain[:-1]):
        if wanted and fits(wanted[-1], node):
            wanted.pop()
    return not wanted


def _px(value: str, default: float = 0.0) -> float:
    match = re.match(r"\s*(-?[\d.]+)", value or "")
    return float(match.group(1)) if match else default


# ---- geometry -----------------------------------------------------------------------------------

IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _times(m, n):
    a, b, c, d, e, f = m
    g, h, i, j, k, w = n
    return (
        a * g + c * h,
        b * g + d * h,
        a * i + c * j,
        b * i + d * j,
        a * k + c * w + e,
        b * k + d * w + f,
    )


def _at(m, x, y):
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


def _numbers(text: str) -> list[float]:
    return [float(n) for n in re.findall(r"-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", text or "")]


def _transform(text: str | None):
    out = IDENTITY
    for name, inner in re.findall(r"(\w+)\(([^)]*)\)", text or ""):
        n = _numbers(inner)
        if name == "translate":
            step = (1, 0, 0, 1, n[0], n[1] if len(n) > 1 else 0)
        elif name == "scale":
            step = (n[0], 0, 0, n[1] if len(n) > 1 else n[0], 0, 0)
        elif name == "rotate":
            turn = math.radians(n[0])
            step = (math.cos(turn), math.sin(turn), -math.sin(turn), math.cos(turn), 0, 0)
            if len(n) == 3:
                step = _times(_times((1, 0, 0, 1, n[1], n[2]), step), (1, 0, 0, 1, -n[1], -n[2]))
        else:
            raise CannotDraw(f"transform {name}")
        out = _times(out, step)
    return out


def _arc(x1, y1, rx, ry, turn, large, sweep, x2, y2):
    """Points of an elliptical arc (SVG 1.1, F.6.5), the first one left out."""
    if not rx or not ry or (x1, y1) == (x2, y2):
        return [(x2, y2)]
    phi = math.radians(turn)
    cos, sin = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    px, py = cos * dx + sin * dy, -sin * dx + cos * dy
    rx, ry = abs(rx), abs(ry)
    grow = math.sqrt(max(1.0, (px / rx) ** 2 + (py / ry) ** 2))
    rx, ry = rx * grow, ry * grow
    under = (rx * py) ** 2 + (ry * px) ** 2
    root = math.sqrt(max(0.0, ((rx * ry) ** 2 - under) / under)) if under else 0.0
    root = -root if bool(large) == bool(sweep) else root
    cx, cy = root * rx * py / ry, -root * ry * px / rx
    mx = cos * cx - sin * cy + (x1 + x2) / 2
    my = sin * cx + cos * cy + (y1 + y2) / 2
    start = math.atan2((py - cy) / ry, (px - cx) / rx)
    sweep_by = math.atan2((-py - cy) / ry, (-px - cx) / rx) - start
    if sweep and sweep_by < 0:
        sweep_by += 2 * math.pi
    if not sweep and sweep_by > 0:
        sweep_by -= 2 * math.pi
    steps = max(4, int(abs(sweep_by) / (math.pi / 24)) + 1)
    out = []
    for i in range(1, steps + 1):
        a = start + sweep_by * i / steps
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cos * x - sin * y + mx, sin * x + cos * y + my))
    return out


_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "Q": 4, "C": 6, "A": 7, "Z": 0}


def _path(d: str) -> list[tuple[list[tuple[float, float]], bool]]:
    """[(points, closed), …], curves cut into short lines."""
    subs: list[tuple[list, bool]] = []
    points: list[tuple[float, float]] = []
    x = y = 0.0
    for letter, inner in re.findall(r"([A-Za-z])([^A-Za-z]*)", d):
        kind = letter.upper()
        if kind not in _ARGS:
            raise CannotDraw(f"path command {letter}")
        if kind == "Z":
            if points:
                subs.append((points, True))
                x, y = points[0]
            points = []
            continue
        n, count = _numbers(inner), _ARGS[kind]
        if not n or len(n) % count:
            raise CannotDraw(f"path command {letter} {inner.strip()}")
        for i in range(0, len(n), count):
            a = n[i : i + count]
            if letter.islower():
                if kind == "H":
                    a = [a[0] + x]
                elif kind == "V":
                    a = [a[0] + y]
                elif kind == "A":
                    a = [*a[:5], a[5] + x, a[6] + y]
                else:
                    a = [v + (x if k % 2 == 0 else y) for k, v in enumerate(a)]
            if kind == "M" and i == 0:
                if len(points) > 1:
                    subs.append((points, False))
                points = [(a[0], a[1])]
            else:
                points = points or [(x, y)]
                if kind in "ML":
                    points.append((a[0], a[1]))
                elif kind == "H":
                    points.append((a[0], y))
                elif kind == "V":
                    points.append((x, a[0]))
                elif kind == "A":
                    points += _arc(x, y, *a)
                else:
                    points += _curve([(x, y), *zip(a[::2], a[1::2], strict=True)])
            x, y = points[-1]
    if len(points) > 1:
        subs.append((points, False))
    return subs


def _curve(ends) -> list[tuple[float, float]]:
    """A quadratic or cubic curve as points, the first one left out."""
    out = []
    for i in range(1, CURVE_STEPS + 1):
        t, row = i / CURVE_STEPS, ends
        while len(row) > 1:
            row = [
                (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                for p, q in zip(row, row[1:], strict=False)
            ]
        out.append(row[0])
    return out


def _round_rect(x, y, w, h, r) -> list[tuple[float, float]]:
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    corners = ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90))
    out = []
    for cx, cy, start in (*corners, (x + r, y + r, 180)):
        for i in range(9):
            a = math.radians(start + 90 * i / 8)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def _outline(node, tag, view) -> list[tuple[list[tuple[float, float]], bool]]:
    def n(name: str) -> float:
        value = node.get(name, "0")
        if value.endswith("%"):  # the paper under a whole picture
            return _px(value) / 100 * view[3 if name in ("y", "height") else 2]
        return _px(value)

    if tag == "rect":
        r = n("rx") or n("ry")
        return [(_round_rect(n("x"), n("y"), n("width"), n("height"), r), True)]
    if tag in ("circle", "ellipse"):
        rx, ry = (n("r"), n("r")) if tag == "circle" else (n("rx"), n("ry"))
        turn = [2 * math.pi * i / 48 for i in range(48)]
        return [([(n("cx") + rx * math.cos(a), n("cy") + ry * math.sin(a)) for a in turn], True)]
    if tag == "line":
        return [([(n("x1"), n("y1")), (n("x2"), n("y2"))], False)]
    if tag in ("polygon", "polyline"):
        flat = _numbers(node.get("points", ""))
        return [(list(zip(flat[::2], flat[1::2], strict=True)), tag == "polygon")]
    return _path(node.get("d", ""))


def _dashes(points, closed, pattern):
    """The drawn pieces of a dashed line."""
    row = [*points, points[0]] if closed else list(points)
    pattern = pattern * 2 if len(pattern) % 2 else pattern
    out, piece, at, left, on = [], [row[0]], 0, pattern[0], True
    for p, q in zip(row, row[1:], strict=False):
        length = math.dist(p, q)
        done = 0.0
        while length - done > left:
            done += left
            spot = (
                p[0] + (q[0] - p[0]) * done / length,
                p[1] + (q[1] - p[1]) * done / length,
            )
            if on:
                out.append([*piece, spot])
            on, at = not on, (at + 1) % len(pattern)
            piece, left = [spot], pattern[at]
        left -= length - done
        if on:
            piece.append(q)
    if on and len(piece) > 1:
        out.append(piece)
    return out


# ---- fonts --------------------------------------------------------------------------------------

# (regular, bold, how wide it runs beside the system typeface the engine measures with)
_SANS = (
    ("Inter-Regular.ttf", "Inter-SemiBold.ttf", 1.0),
    ("Roboto-Regular.ttf", "Roboto-Medium.ttf", 1.0),
    ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", 1.0),
    ("Arial.ttf", "Arial Bold.ttf", 1.0),
    ("arial.ttf", "arialbd.ttf", 1.0),
    ("Arimo-Regular.ttf", "Arimo-Bold.ttf", 1.0),
    ("OpenSans-Regular.ttf", "OpenSans-SemiBold.ttf", 0.96),
    ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf", 0.95),
    ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", 0.88),
    ("NotoSansCJK-Regular.ttc", "NotoSansCJK-Bold.ttc", 0.95),
    ("wqy-zenhei.ttc", "wqy-zenhei.ttc", 0.95),
    ("Arial Unicode.ttf", "Arial Unicode.ttf", 1.0),
    ("NotoSansDevanagari-Regular.ttf", "NotoSansDevanagari-Bold.ttf", 1.0),
)
_MONO = (
    ("LiberationMono-Regular.ttf", "LiberationMono-Bold.ttf", 1.0),
    ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf", 1.0),
    ("Menlo.ttc", "Menlo.ttc", 1.0),
    ("consola.ttf", "consolab.ttf", 1.0),
)


def _font_folders() -> list[Path]:
    home = Path.home()
    found = [
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        home / ".fonts",
        home / ".local/share/fonts",
        Path("/Library/Fonts"),
        Path("/System/Library/Fonts"),
        home / "Library/Fonts",
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
    ]
    spec = importlib.util.find_spec("matplotlib")
    if spec and spec.origin:  # it carries DejaVu Sans, also where the system has no font
        found.append(Path(spec.origin).parent / "mpl-data/fonts/ttf")
    return [folder for folder in found if folder.is_dir()]


@lru_cache(maxsize=1)
def _font_files() -> dict[str, str]:
    wanted = {name for row in (*_SANS, *_MONO) for name in row[:2]}
    found: dict[str, str] = {}
    for folder in _font_folders():
        for here, _, names in os.walk(folder):
            for name in wanted & set(names):
                found.setdefault(name, os.path.join(here, name))
    return found


@lru_cache(maxsize=256)
def _face(name: str, size: int):
    from PIL import ImageFont

    if not name:
        return ImageFont.load_default(size)
    return ImageFont.truetype(_font_files()[name], size)


@lru_cache(maxsize=4096)
def _has(name: str, letter: str) -> bool:
    """True when the font draws this letter, not its box for a missing one."""
    face = _face(name, 40)
    missing = face.getmask("\U0010ffff")
    glyph = face.getmask(letter)
    return (glyph.size, bytes(glyph)) != (missing.size, bytes(missing))


def _font(text: str, bold: bool, mono: bool) -> tuple[str, float]:
    """The first font that has every letter of the text, and its width beside the engine's."""
    letters = {c for c in text if not c.isspace()}
    for regular, heavy, wide in (*(_MONO if mono else ()), *_SANS):
        name = heavy if bold and heavy in _font_files() else regular
        if name in _font_files() and all(_has(name, c) for c in letters):
            return name, wide
    try:  # Pillow's own typeface, from 10.1 on
        if all(_has("", c) for c in letters):
            return "", 1.0
    except (OSError, TypeError):
        pass
    raise CannotDraw("no font on this machine has every letter of the picture")


# ---- drawing ------------------------------------------------------------------------------------


def _colour(value: str) -> tuple[int, int, int] | None:
    value = (value or "").strip()
    if value in ("", "none", "transparent"):
        return None
    if re.fullmatch(r"#[0-9a-fA-F]{3}", value):
        value = "#" + "".join(c * 2 for c in value[1:])
    if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)
    named = {"white": (255, 255, 255), "black": (0, 0, 0)}
    if value in named:
        return named[value]
    raise CannotDraw(f"colour {value}")


class _Sheet:
    def __init__(self, root, scale: float, css: str):
        from PIL import Image

        x, y, w, h = _numbers(root.get("viewBox")) or [
            0,
            0,
            _px(root.get("width")),
            _px(root.get("height")),
        ]
        self.view = (x, y, w, h)
        self.size = (max(1, round(w * scale)), max(1, round(h * scale)))
        smooth = SMOOTH
        while smooth > 1 and self.size[0] * self.size[1] * smooth**2 > MAX_PIXELS:
            smooth -= 1
        self.zoom = scale * smooth
        big = (self.size[0] * smooth, self.size[1] * smooth)
        self.image = Image.new("RGB", big, "white")
        self.base = (self.zoom, 0, 0, self.zoom, -x * self.zoom, -y * self.zoom)
        self.rules = rules(css)
        self.ids = {n.get("id"): n for n in root.iter() if n.get("id")}

    # -- masks

    def _mask(self, box):
        """An empty mask for one part of the sheet, and where it lies; None outside the sheet."""
        from PIL import Image, ImageDraw

        x0, y0 = max(0, math.floor(box[0]) - 1), max(0, math.floor(box[1]) - 1)
        x1 = min(self.image.width, math.ceil(box[2]) + 2)
        y1 = min(self.image.height, math.ceil(box[3]) + 2)
        if x1 <= x0 or y1 <= y0:
            return None
        mask = Image.new("L", (x1 - x0, y1 - y0), 0)
        return mask, ImageDraw.Draw(mask), x0, y0

    def _paint(self, made, colour, opacity):
        mask, _, x, y = made
        if opacity < 1:
            mask = mask.point(lambda v: round(v * opacity))
        self.image.paste(colour, (x, y, x + mask.width, y + mask.height), mask)

    def _fill(self, subs, colour, opacity):
        points = [p for row, _ in subs for p in row]
        made = self._mask(_bounds(points))
        if made is None:
            return
        for row, _ in subs:
            if len(row) > 2:
                made[1].polygon([(x - made[2], y - made[3]) for x, y in row], fill=255)
        self._paint(made, colour, opacity)

    def _stroke(self, subs, style, width, colour, opacity):
        points = [p for row, _ in subs for p in row]
        x0, y0, x1, y1 = _bounds(points)
        made = self._mask((x0 - width, y0 - width, x1 + width, y1 + width))
        if made is None:
            return
        _, pen, left, top = made
        half = width / 2
        dash = _numbers(style.get("stroke-dasharray", "")) if style else []
        cap = style.get("stroke-linecap") == "round"
        grow = width / max(_px(style.get("stroke-width", "1"), 1.0), 1e-6)

        def dot(x, y):
            pen.ellipse((x - half, y - half, x + half, y + half), fill=255)

        for row, closed in subs:
            pieces = [(row, closed)]
            if any(dash):
                pieces = [(p, False) for p in _dashes(row, closed, [d * grow for d in dash])]
            for piece, whole in pieces:
                line = [(x - left, y - top) for x, y in piece]
                line = [*line, line[0]] if whole else line
                for (ax, ay), (bx, by) in zip(line, line[1:], strict=False):
                    length = math.hypot(bx - ax, by - ay)
                    if length:
                        ox, oy = (by - ay) / length * half, (ax - bx) / length * half
                        pen.polygon(
                            [(ax + ox, ay + oy), (bx + ox, by + oy), (bx - ox, by - oy)]
                            + [(ax - ox, ay - oy)],
                            fill=255,
                        )
                square = whole and len(piece) == 4 and style.get("stroke-linejoin") != "round"
                for x, y in line[:-1] if whole else line[1:-1]:
                    if square:
                        pen.rectangle((x - half, y - half, x + half, y + half), fill=255)
                    else:
                        dot(x, y)
                if cap and not whole:
                    dot(*line[0])
                    dot(*line[-1])
        self._paint(made, colour, opacity)

    # -- elements

    def style(self, node, chain, parent):
        said = {k: v for k, v in parent.items() if k in _INHERITED}
        for key in _KNOWN:
            if node.get(key) is not None:
                said[key] = node.get(key)
        for _, parts, values in self.rules:
            if _matches(parts, chain):
                said.update(values)
        for line in (node.get("style") or "").split(";"):
            key, _, value = line.partition(":")
            if key.strip() in _KNOWN:
                said[key.strip()] = value.strip()
        return said

    def draw(self, node, matrix, chain, parent, opacity=1.0):
        tag = node.tag.rpartition("}")[2]
        if tag in ("title", "desc", "style", "defs", "marker", "pattern"):
            return
        chain = [*chain, (tag, frozenset((node.get("class") or "").split()))]
        style = self.style(node, chain, parent)
        opacity *= _px(style.get("opacity", "1"), 1.0)
        if style.get("display") == "none" or opacity <= 0:
            return
        matrix = _times(matrix, _transform(node.get("transform")))
        if tag in ("svg", "g", "a"):
            for child in node:
                self.draw(child, matrix, chain, style, opacity)
        elif tag == "text":
            self.text(node, matrix, style, opacity)
        elif tag in ("rect", "circle", "ellipse", "line", "polygon", "polyline", "path"):
            self.shape(node, tag, matrix, chain, style, opacity)
        else:
            raise CannotDraw(f"element {tag}")

    def shape(self, node, tag, matrix, chain, style, opacity):
        subs = _outline(node, tag, self.view)
        placed = [([_at(matrix, *p) for p in row], closed) for row, closed in subs if row]
        if not placed:
            return
        fill = style.get("fill", "#000000")
        if tag != "line" and fill != "none":
            shown = opacity * _px(style.get("fill-opacity", "1"), 1.0)
            linked = re.fullmatch(r"url\(\s*#([\w-]+)\s*\)", fill)
            if linked:
                self.pattern(self.ids.get(linked.group(1)), placed, matrix, chain, shown)
            else:
                self._fill(placed, _colour(fill), shown)
        colour = _colour(style.get("stroke", "none"))
        wide = _px(style.get("stroke-width", "1"), 1.0)
        if colour and wide:
            width = wide * math.sqrt(abs(matrix[0] * matrix[3] - matrix[1] * matrix[2]))
            shown = opacity * _px(style.get("stroke-opacity", "1"), 1.0)
            self._stroke(placed, style, width, colour, shown)
        for end in ("start", "end"):
            linked = re.fullmatch(r"url\(#([\w-]+)\)", node.get(f"marker-{end}") or "")
            if linked:
                self.head(self.ids.get(linked.group(1)), subs, matrix, chain, wide, end, opacity)

    def head(self, marker, subs, matrix, chain, wide, end, opacity):
        """A line head: its drawing, turned along the first or the last piece of the line."""
        if marker is None:
            raise CannotDraw("a line head that is not in the picture")
        row = subs[0][0] if end == "start" else subs[-1][0][::-1]
        tip = row[0]
        other = next((p for p in row[1:] if math.dist(p, tip) > 1e-6), None)
        if other is None:
            return
        dx, dy = tip[0] - other[0], tip[1] - other[1]
        if end == "start":
            dx, dy = -dx, -dy
        turn = math.degrees(math.atan2(dy, dx))
        box = _numbers(marker.get("viewBox")) or [0, 0, 1, 1]
        size = _px(marker.get("markerWidth", "3")), _px(marker.get("markerHeight", "3"))
        unit = 1.0 if marker.get("markerUnits") == "userSpaceOnUse" else wide
        grow = min(size[0] * unit / box[2], size[1] * unit / box[3])
        place = _times(matrix, _transform(f"translate({tip[0]} {tip[1]}) rotate({turn})"))
        place = _times(place, _transform(f"scale({grow})"))
        place = _times(place, _transform(f"translate({-_px(marker.get('refX', '0'))} 0)"))
        place = _times(place, _transform(f"translate(0 {-_px(marker.get('refY', '0'))})"))
        for child in marker:
            self.draw(child, place, chain[:1], {}, opacity)

    def pattern(self, node, placed, matrix, chain, opacity):
        """Fill a shape with a pattern: draw its tiles over the box, keep what the shape covers."""
        from PIL import Image

        if node is None:
            raise CannotDraw("a pattern that is not in the picture")
        points = [p for row, _ in placed for p in row]
        made = self._mask(_bounds(points))
        if made is None:
            return
        mask, pen, left, top = made
        for row, _ in placed:
            pen.polygon([(x - left, y - top) for x, y in row], fill=255)
        turn = _times(self.base, _transform(node.get("patternTransform")))
        wide, high = _px(node.get("width")), _px(node.get("height"))
        a, b, c, d, e, f = turn
        det = a * d - b * c
        corners = [
            ((d * (x - e) - c * (y - f)) / det, (a * (y - f) - b * (x - e)) / det)
            for x in (left, left + mask.width)
            for y in (top, top + mask.height)
        ]
        x0, y0, x1, y1 = _bounds(corners)
        under = self.image
        self.image = under.copy()
        for i in range(math.floor(x0 / wide), math.ceil(x1 / wide)):
            for j in range(math.floor(y0 / high), math.ceil(y1 / high)):
                spot = _times(turn, (1, 0, 0, 1, i * wide, j * high))
                for child in node:
                    self.draw(child, spot, chain[:1], {}, opacity)
        box = (left, top, left + mask.width, top + mask.height)
        tiles, self.image = self.image.crop(box), under
        under.paste(Image.composite(tiles, under.crop(box), mask), box)

    def text(self, node, matrix, style, opacity):
        if len(node):
            raise CannotDraw("text in parts")
        words = " ".join((node.text or "").split())
        colour = _colour(style.get("fill", "#000000"))
        if not words or colour is None:
            return
        from PIL import ImageDraw

        bold = _px(style.get("font-weight", "400"), 400) >= 600 or "bold" in style.get(
            "font-weight", ""
        )
        name, wide = _font(words, bold, "mono" in style.get("font-family", "").lower())
        size = _px(style.get("font-size", "16"), 16) * matrix[0] * wide
        face = _face(name, max(1, round(size)))
        x, y = _at(matrix, _px(node.get("x", "0")), _px(node.get("y", "0")))
        anchor = {"middle": "ms", "end": "rs"}.get(style.get("text-anchor", ""), "ls")
        halo = _colour(style.get("stroke", "none"))
        edge = _px(style.get("stroke-width", "1"), 1.0) * matrix[0] / 2
        pen = ImageDraw.Draw(self.image)
        if halo and "stroke" in style.get("paint-order", ""):
            pen.text((x, y), words, halo, face, anchor, stroke_width=round(edge), stroke_fill=halo)
        if opacity >= 1:
            pen.text((x, y), words, colour, face, anchor)
            return
        made = self._mask(pen.textbbox((x, y), words, face, anchor))
        if made:
            made[1].text((x - made[2], y - made[3]), words, 255, face, anchor)
            self._paint(made, colour, opacity)


def _bounds(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def draw(svg: str, out: Path, scale: float = 2) -> None:
    """Write `out` as a PNG of the printable SVG text; raises CannotDraw when it cannot."""
    from PIL import Image

    root = ET.fromstring(svg)
    if root.tag.rpartition("}")[2] != "svg":
        raise CannotDraw("not an SVG document")
    css = "".join(n.text or "" for n in root.iter() if n.tag.rpartition("}")[2] == "style")
    sheet = _Sheet(root, scale, css)
    sheet.draw(root, sheet.base, [], {})
    image = sheet.image
    if image.size != sheet.size:
        image = image.resize(sheet.size, Image.Resampling.LANCZOS)
    image.save(out, format="PNG", optimize=True)
