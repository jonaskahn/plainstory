"""The kit's own SVG pictures drawn as PNG with Pillow, when no SVG program is on the machine."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from kitlib import pngdraw, raster
from tests.draw_full import SCRIPTS

TYPE = (SCRIPTS.parent / "references/type-flowchart.md").read_text(encoding="utf-8")
SPEC = json.loads(TYPE.split("```json\n")[1].split("```")[0])
SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="40" viewBox="0 0 {w} 40">'
    "<style>.box {{ fill: #cc0000; }} text {{ font-size: 14px; }}</style>{body}</svg>"
)


@unittest.skipUnless(pngdraw.available(), "Pillow is not on this machine")
class PillowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def draw(self, body, width=60):
        from PIL import Image

        out = self.folder / "out.png"
        pngdraw.draw(SVG.format(w=width, body=body), out, 2)
        with Image.open(out) as image:
            return image.convert("RGB")

    def test_the_picture_is_twice_the_size_on_white_with_the_styles_colours(self):
        image = self.draw('<rect class="box" x="10" y="10" width="20" height="20"/>')
        self.assertEqual(image.size, (120, 80))
        self.assertEqual(image.getpixel((2, 2)), (255, 255, 255))
        self.assertEqual(image.getpixel((40, 40)), (204, 0, 0))

    def test_a_background_in_percent_covers_the_page(self):
        image = self.draw('<rect class="box" width="100%" height="100%"/>')
        self.assertEqual(image.getpixel((118, 78)), (204, 0, 0))

    def test_words_leave_ink(self):
        image = self.draw('<text x="4" y="24">Refund</text>')
        self.assertLess(image.convert("L").getextrema()[0], 80)

    def test_a_shape_it_does_not_know_is_refused_and_not_left_out(self):
        for body in ('<use href="#a"/>', '<image href="a.png"/>'):
            with self.assertRaises(pngdraw.CannotDraw):
                self.draw(body)

    def test_a_real_picture_in_three_styles(self):
        spec, svg = self.folder / "a.json", self.folder / "a.svg"
        for style in ("ink", "sketch", "ticket"):
            spec.write_text(json.dumps({**SPEC, "style": style}))
            done = subprocess.run(
                [sys.executable, str(SCRIPTS / "render_diagram.py"), str(spec), str(svg)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            png = self.folder / f"{style}.png"
            name = raster.convert(svg, png, converters=[raster.Converter("pillow")])
            self.assertEqual(name, "pillow")
            self.assertGreater(png.stat().st_size, 5000)


if __name__ == "__main__":
    unittest.main()
