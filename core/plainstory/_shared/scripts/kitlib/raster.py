"""PNG twins of the diagrams: a picture anyone can open, paste or attach.

The docs keep `diagrams/FEAT-001.flow.svg`; `diagrams/FEAT-001.flow.png` lies beside it, for a
chat, a slide or a tracker that shows no SVG. It is made at 2x by the first converter found on
this machine, tried in order:

    cairosvg (Python, if importable) · rsvg-convert · inkscape · Pillow (kitlib/pngdraw.py draws
    the kit's own pictures) · ImageMagick (`magick`, or `convert` outside Windows) · a headless
    Chrome, Chromium or Edge (a screenshot at the SVG's own width and height, white background)

A converter that fails is skipped and the next one tried. Nothing is installed or downloaded:
with none, `NoConverter` carries what was tried and `ask()` names the easiest install for this
system. The SVG is never touched; drawing never depends on a PNG.

A PNG is stale when it is missing, older than its SVG, or the SVG hash recorded for it in
`.metadata/diagram-png.json` differs (or was never recorded). A PNG is made when a picture is
kept (`keep`), on request (`render_diagram.py png`) and by ps-ship right before a publish. A try
that nobody kept gets none.
"""

from __future__ import annotations

import base64
import contextlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from kitlib import fsio, hashing, paths, pngdraw

SCALE = 2
TIMEOUT = 120
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

CHROME_NAMES = (
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "chrome",
    "msedge",
    "microsoft-edge",
    "microsoft-edge-stable",
)
CHROME_PATHS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)
# The easiest converter to add, per system: rsvg-convert where a package manager has it.
INSTALL = {
    "macOS": "brew install librsvg",
    "Linux": "sudo apt install librsvg2-bin",
    "Windows": "winget install ImageMagick.ImageMagick",
}


class NoConverter(RuntimeError):
    """No converter on this machine could turn the SVG into a PNG."""

    def __init__(self, tried: list[dict[str, str]]):
        self.tried = tried
        super().__init__("no SVG to PNG converter found")


@dataclass(frozen=True)
class Converter:
    name: str  # cairosvg, rsvg-convert, inkscape, pillow, magick, convert, chrome
    exe: str = ""


def _system(name: str | None = None) -> str:
    raw = name or platform.system()
    return {"Darwin": "macOS"}.get(raw, raw)


def _has_cairosvg() -> bool:
    try:
        import cairosvg  # noqa: F401
    except Exception:  # a missing cairo library raises OSError, not ImportError
        return False
    return True


def candidates(
    which: Callable[[str], str | None] = shutil.which,
    *,
    has_cairosvg: Callable[[], bool] = _has_cairosvg,
    has_pillow: Callable[[], bool] = pngdraw.available,
    exists: Callable[[str], bool] = os.path.isfile,
    system: str | None = None,
) -> list[Converter]:
    """The converters this machine has, in the order they are tried."""
    found = [Converter("cairosvg")] if has_cairosvg() else []
    for name in ("rsvg-convert", "inkscape", "pillow", "magick", "convert"):
        if name == "pillow":
            found += [Converter(name)] if has_pillow() else []
            continue
        if name == "convert" and _system(system) == "Windows":
            continue  # convert.exe is the Windows disk tool, not ImageMagick
        exe = which(name)
        if exe:
            found.append(Converter(name, exe))
    chrome = next((exe for exe in map(which, CHROME_NAMES) if exe), None)
    chrome = chrome or next((p for p in CHROME_PATHS if exists(p)), None)
    if chrome:
        found.append(Converter("chrome", chrome))
    return found


def svg_size(text: str) -> tuple[int, int]:
    """Width and height in CSS pixels from the root element: width/height, else viewBox."""
    root = re.search(r"<svg\b[^>]*>", text, re.S)
    if not root:
        raise ValueError("not an SVG document")
    tag = root.group(0)

    def attr(name: str) -> str | None:
        match = re.search(rf'\s{name}\s*=\s*["\']([^"\']+)["\']', tag)
        return match.group(1) if match else None

    def number(value: str | None) -> float | None:
        match = re.fullmatch(r"\s*([0-9.]+)\s*(px)?\s*", value or "")
        return float(match.group(1)) if match else None

    width, height = number(attr("width")), number(attr("height"))
    box = [float(v) for v in re.split(r"[\s,]+", (attr("viewBox") or "").strip()) if v]
    if (width is None or height is None) and len(box) == 4:
        width = width or box[2]
        height = height or box[3]
    if not width or not height:
        raise ValueError("the SVG names no width and height")
    return max(1, round(width)), max(1, round(height))


_ROOT_BLOCK = re.compile(r"(?<![\w\])])\:root\s*\{([^{}]*)\}")
_CUSTOM = re.compile(r"(--[\w-]+)\s*:\s*([^;]+);")
_VAR = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*(?:\([^()]*\)[^()]*)*))?\)")


def printable(text: str) -> str:
    """The SVG as a converter without CSS custom properties can draw it: each `var(--x)` is
    replaced by its value in the plain `:root` blocks (the light theme; a drawing style adds a
    block of its own and the last value wins). The theme blocks then only define unused
    properties, so the picture comes out in light colours everywhere. Arrow heads get an
    `orient` that every converter turns (`_turned`)."""
    # Without the dark theme, only light values are left.
    text = _halos(_turned(_static_style(text)))
    values: dict[str, str] = {}
    for block in _ROOT_BLOCK.finditer(text):
        values.update({k: v.strip() for k, v in _CUSTOM.findall(block.group(1))})
    if not values:
        return text
    for _ in range(5):  # a value may itself use another property
        new = _VAR.sub(lambda m: values.get(m.group(1), (m.group(2) or "").strip()), text)
        if new == text:
            break
        text = new
    return text


_MARKER = re.compile(
    r"<marker\b([^>]*?)\sorient=\"auto-start-reverse\"([^>]*)>(.*?)</marker>", re.S
)


def _turned(text: str) -> str:
    """Markers with `orient="auto"`: some converters leave `auto-start-reverse` unturned, so a
    head on a vertical line points sideways. A marker used at the start of a line gets a twin
    whose drawing is turned round."""
    starts = set(re.findall(r'marker-start="url\(#([^)]+)\)"', text))

    def both(match: re.Match) -> str:
        attrs, inner = match[1] + match[2], match[3]
        out = f'<marker{attrs} orient="auto">{inner}</marker>'
        said = dict(re.findall(r'\b(id|refX|refY|viewBox)="([^"]*)"', attrs))
        name = said.get("id", "")
        if name in starts:
            # Turned round inside its own box, so nothing is cut off at the edge of the marker.
            x, y, w, h = (float(n) for n in said.get("viewBox", "0 0 0 0").split())
            twin = attrs.replace(f'id="{name}"', f'id="{name}-start"', 1)
            for axis, total in (("refX", 2 * x + w), ("refY", 2 * y + h)):
                turned = f"{total - float(said.get(axis, 0)):g}"
                twin = twin.replace(f'{axis}="{said.get(axis)}"', f'{axis}="{turned}"', 1)
            turn = f"rotate(180 {x + w / 2:g} {y + h / 2:g})"
            out += f'<marker{twin} orient="auto"><g transform="{turn}">{inner}</g></marker>'
            made.add(name)
        return out

    made: set[str] = set()
    text = _MARKER.sub(both, text)
    for name in made:
        text = text.replace(f'marker-start="url(#{name})"', f'marker-start="url(#{name}-start)"')
    return text


_HALO = re.compile(r'<text\b([^>]*\bclass=")([^"]*\bhalo\b[^"]*)("[^>]*>.*?</text>)', re.S)


def _halos(text: str) -> str:
    """Each word with a halo twice: with it, then plain on top. A converter that ignores
    `paint-order` draws the halo over the letters and the word would be gone."""

    def twice(match: re.Match) -> str:
        plain = " ".join(name for name in match[2].split() if name != "halo")
        return f"{match[0]}<text{match[1]}{plain}{match[3]}"

    return _HALO.sub(twice, text)


_AT_BLOCK = re.compile(r"@(?:media|supports|keyframes)[^{]*\{")
_SVG_RULE = re.compile(r"(?m)^\s*svg\s*\{[^{}]*\}")


def _static_style(text: str) -> str:
    """Drop the style that only a browser page uses: `@media`, `@supports` and `@keyframes`
    blocks (dark theme, motion, print) and the `svg { … }` page-layout rule, whose
    `height: auto` makes cairosvg draw an empty picture."""
    out, i = [], 0
    while (found := _AT_BLOCK.search(text, i)) is not None:
        out.append(text[i : found.start()])
        j, depth = found.end(), 1
        while j < len(text) and depth:
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            j += 1
        i = j
    out.append(text[i:])
    return _SVG_RULE.sub("", "".join(out))


def _command(conv: Converter, svg: Path, out: Path, scale: int, work: Path) -> list[str]:
    dpi = str(96 * scale)
    if conv.name == "rsvg-convert":
        return [conv.exe, "-z", str(scale), "-b", "white", "-o", str(out), str(svg)]
    if conv.name == "inkscape":
        return [
            conv.exe,
            "--export-type=png",
            f"--export-filename={out}",
            f"--export-dpi={dpi}",
            "--export-background=white",
            "--export-background-opacity=1",
            str(svg),
        ]
    if conv.name in ("magick", "convert"):
        return [conv.exe, "-background", "white", "-density", dpi, str(svg), "-flatten", str(out)]
    if conv.name == "chrome":
        text = svg.read_text(encoding="utf-8")
        width, height = svg_size(text)
        data = base64.b64encode(text.encode("utf-8")).decode("ascii")
        page = work / "page.html"
        page.write_text(
            "<!doctype html><html><head><style>html,body{margin:0;background:#fff;"
            "overflow:hidden}img{display:block}</style></head><body>"
            f'<img width="{width}" height="{height}" src="data:image/svg+xml;base64,{data}">'
            "</body></html>",
            encoding="utf-8",
        )
        command = [
            conv.exe,
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={work / 'profile'}",
            f"--force-device-scale-factor={scale}",
            "--default-background-color=FFFFFFFF",
            f"--window-size={width},{height}",
            f"--screenshot={out}",
        ]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            command.append("--no-sandbox")  # Chrome refuses to start as root otherwise
        return [*command, page.resolve().as_uri()]
    raise ValueError(f"unknown converter {conv.name}")


def _cairosvg(svg: Path, out: Path, scale: int) -> None:
    import cairosvg

    cairosvg.svg2png(url=str(svg), write_to=str(out), scale=scale, background_color="white")


def convert(
    svg: Path,
    png: Path,
    *,
    scale: int = SCALE,
    converters: list[Converter] | None = None,
    run: Callable[..., subprocess.CompletedProcess] | None = None,
) -> str:
    """Write `png` from `svg` with the first converter that works; return its name.

    The PNG is written to a temporary file and moved into place only when it is a real PNG,
    so a failed try never leaves a broken file. Raises NoConverter when every one failed.
    """
    convs = candidates() if converters is None else converters
    run = run or subprocess.run
    tried: list[dict[str, str]] = []
    for conv in convs:
        with tempfile.TemporaryDirectory(prefix="ps-png-") as tmp:
            work = Path(tmp)
            out = work / "out.png"
            source = work / "in.svg"
            try:
                source.write_text(printable(svg.read_text(encoding="utf-8")), encoding="utf-8")
                if conv.name == "cairosvg":
                    _cairosvg(source, out, scale)
                elif conv.name == "pillow":
                    pngdraw.draw(source.read_text(encoding="utf-8"), out, scale)
                else:
                    done = run(
                        _command(conv, source, out, scale, work),
                        capture_output=True,
                        text=True,
                        timeout=TIMEOUT,
                        check=False,
                    )
                    if done.returncode != 0:
                        raise RuntimeError((done.stderr or done.stdout or "").strip()[:200])
                if not out.is_file() or out.read_bytes()[:8] != PNG_MAGIC:
                    raise RuntimeError("no PNG was written")
                png.parent.mkdir(parents=True, exist_ok=True)
                fd, part = tempfile.mkstemp(dir=png.parent, prefix=f".{png.name}.", suffix=".tmp")
                os.close(fd)
                try:
                    shutil.copyfile(out, part)
                    os.chmod(part, 0o644)
                    os.replace(part, png)
                except BaseException:
                    with contextlib.suppress(FileNotFoundError):
                        os.unlink(part)
                    raise
                return conv.name
            except Exception as exc:  # any failure: try the next converter
                tried.append({"converter": conv.name, "error": str(exc) or type(exc).__name__})
    raise NoConverter(tried)


def ask(needs: list[str], tried: list[dict[str, str]], system: str | None = None) -> dict:
    """The question for the person when no converter works: install one, or skip the PNGs."""
    here = _system(system)
    return {
        "ask": {
            "question": (
                "No program on this computer turns the diagrams (SVG) into PNG pictures for "
                "the tracker. Install one, or go on without the pictures?"
            ),
            "install": INSTALL.get(here, INSTALL["Linux"]),
            "install_by_system": INSTALL,
            "any_of": "cairosvg or Pillow (pip), rsvg-convert, inkscape, ImageMagick, Chrome, Edge",
            "choices": [
                "install it, then run the same command again",
                "skip the PNG pictures (--skip-png); the SVGs stay in the project docs",
            ],
            "needs": needs,
            "tried": tried,
        }
    }


# --- which PNGs a text needs, and whether they are fresh ---------------------------------

_IMAGE_LINE = re.compile(r"^(\s*)!\[([^\]]*)\]\(\s*([^)\s]+)[^)]*\)\s*$")


def png_of(svg: str) -> str:
    """`diagrams/FEAT-001.flow.svg` → `diagrams/FEAT-001.flow.png`."""
    return svg[: -len(".svg")] + ".png" if svg.endswith(".svg") else svg + ".png"


def _diagram(ref: str, home: Path, base: Path) -> str | None:
    """The project-relative `diagrams/*.svg` an image link points to, else None."""
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:|^[/\\]", ref):
        return None
    target = (home / ref.split("#", 1)[0]).resolve()
    folder = (base / paths.DIAGRAMS).resolve()
    if target.suffix != ".svg" or target.parent != folder or not target.is_file():
        return None
    return f"{paths.DIAGRAMS}/{target.name}"


def embedded(text: str, home: Path, base: Path) -> list[dict[str, str]]:
    """Each diagram a Markdown text embeds as an image line, read from the folder `home`."""
    found: list[dict[str, str]] = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        match = None if fenced else _IMAGE_LINE.match(line)
        svg = _diagram(match.group(3), home, base) if match else None
        if svg and svg not in {f["svg"] for f in found}:
            found.append({"svg": svg, "png": png_of(svg), "alt": " ".join(match.group(2).split())})
    return found


def _record(base: Path) -> dict:
    path = base / paths.DIAGRAM_PNG
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    pngs = data.get("pngs") if isinstance(data, dict) else None
    return pngs if isinstance(pngs, dict) else {}


def _svg_hash(base: Path, svg: str) -> str:
    return hashing.text_hash((base / svg).read_text(encoding="utf-8"))


def state(base: Path, svg: str) -> str:
    """`fresh`, `missing` or `stale` for the PNG twin of one project-relative SVG."""
    png = base / png_of(svg)
    if not png.is_file():
        return "missing"
    # The recorded SVG hash decides; file dates only when no record exists (a fresh clone
    # resets dates, so they must not mark a recorded twin stale).
    entry = _record(base).get(png_of(svg))
    if isinstance(entry, dict):
        return "fresh" if entry.get("svg") == _svg_hash(base, svg) else "stale"
    if png.stat().st_mtime_ns < (base / svg).stat().st_mtime_ns:
        return "stale"
    return "fresh"


def remember(base: Path, svg: str, converter: str, scale: int = SCALE) -> None:
    pngs = _record(base)
    pngs[png_of(svg)] = {"svg": _svg_hash(base, svg), "converter": converter, "scale": scale}
    text = json.dumps({"version": 1, "pngs": dict(sorted(pngs.items()))}, indent=1)
    fsio.atomic_write(base / paths.DIAGRAM_PNG, text + "\n")


def ensure(
    base: Path,
    svgs: list[str],
    *,
    skip: bool = False,
    force: bool = False,
    converters: list[Converter] | None = None,
    run: Callable[..., subprocess.CompletedProcess] | None = None,
) -> dict:
    """Make the missing or stale PNG twins of `svgs`. Never raises for a missing converter:
    the result's `ask` holds the question, and `left` the PNGs that could not be made."""
    result: dict = {"made": [], "fresh": [], "left": [], "converter": None, "ask": None}
    todo = []
    for svg in dict.fromkeys(svgs):
        if not force and state(base, svg) == "fresh":
            result["fresh"].append(png_of(svg))
        else:
            todo.append(svg)
    if not todo or skip:
        result["left"] = [png_of(s) for s in todo]
        return result
    convs = candidates() if converters is None else converters
    tried: list[dict[str, str]] = []
    for svg in todo:
        try:
            name = convert(base / svg, base / png_of(svg), converters=convs, run=run)
        except NoConverter as exc:
            tried = exc.tried
            result["left"].append(png_of(svg))
            continue
        remember(base, svg, name)
        result["made"].append(png_of(svg))
        result["converter"] = name
    if result["left"]:
        result["ask"] = ask(result["left"], tried)["ask"]
    return result


NO_PNG = (
    "Only the SVG was saved: no program on this computer turns it into a PNG. "
    "The SVG opens in any browser. Installing one ({install}) adds the PNG next time."
)


def keep(base: Path, svg: str) -> dict:
    """The PNG beside a picture the person keeps: `{"png": path}`, or `{"png": None, "note": …}`
    with a sentence for the person. The SVG is saved either way; nothing is ever installed."""
    made = ensure(base, [svg])
    if made["left"]:
        return {"png": None, "note": _no_png()}
    return {"png": png_of(svg)}


def keep_beside(svg: Path) -> dict:
    """`keep` for a picture saved outside the project's own diagrams folder."""
    png = svg.with_suffix(".png")
    try:
        convert(svg, png)
    except NoConverter:
        return {"png": None, "note": _no_png()}
    return {"png": str(png)}


def _no_png() -> str:
    return NO_PNG.format(install=INSTALL.get(_system(), INSTALL["Linux"]))


def attachments(text: str, home: Path, base: Path) -> tuple[list[str], list[str]]:
    """The fresh PNG twins of the diagrams a text embeds, and those that are not ready."""
    ready, not_ready = [], []
    for row in embedded(text, home, base):
        (ready if state(base, row["svg"]) == "fresh" else not_ready).append(row["png"])
    return ready, not_ready


def for_tracker(text: str, home: Path, base: Path) -> str:
    """The text with each embedded diagram line replaced by a line a tracker can show: the PNG
    is attached to the item (Jira by upload; GitHub and GitLab by hand). A diagram whose PNG is
    not ready says it stays in the project docs. Other lines are kept as written."""
    out = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        match = None if fenced else _IMAGE_LINE.match(line)
        svg = _diagram(match.group(3), home, base) if match else None
        if not svg:
            out.append(line)
            continue
        alt = " ".join(match.group(2).split()) or Path(svg).stem
        name = Path(png_of(svg)).name
        if state(base, svg) == "fresh":
            out.append(f"{match.group(1)}Diagram: {alt} (see attached {name})")
        else:
            out.append(f"{match.group(1)}Diagram: {alt} (kept in the project docs as {svg})")
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")
