"""PNG twins of the diagrams: which converter runs, when a PNG is stale, the ask when none
exists, and how a publish lists, references and uploads the PNGs."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from kitlib import (
    hashing,
    jira_mock,
    jira_rest,
    paths,
    publish,
    raster,
    review,
    workspace,
    writelog,
)
from tests import test_tracker, test_workflow
from tests.draw_full import SCRIPTS
from tests.support import put_tasks

sys.path.insert(0, str(SCRIPTS))
import render_diagram  # noqa: E402

SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="60" viewBox="0 0 120 60">'
    '<rect width="120" height="60" fill="#eee"/></svg>\n'
)
PNG = raster.PNG_MAGIC + b"fake image bytes"
publish_cli = test_tracker._load("publish_cli_t", "skills/ps-ship/scripts/publish.py")  # noqa: SLF001
tracker_apply = test_tracker.tracker_apply


def fake_run(works=("rsvg-convert",)):
    """A subprocess.run stand-in: a converter named in `works` writes a PNG, others fail."""
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        name = Path(command[0]).name
        if name not in works:
            return subprocess.CompletedProcess(command, 1, "", f"{name}: cannot read SVG")
        out = next(
            (
                a.split("=", 1)[1]
                for a in command
                if a.startswith(("--screenshot=", "--export-filename="))
            ),
            None,
        )
        if out is None:
            out = command[command.index("-o") + 1] if "-o" in command else command[-1]
        Path(out).write_bytes(PNG)
        return subprocess.CompletedProcess(command, 0, "", "")

    run.calls = calls
    return run


class ConverterChoiceTests(unittest.TestCase):
    def which(self, *names):
        return lambda name: f"/usr/bin/{name}" if name in names else None

    def test_the_order_is_cairosvg_rsvg_inkscape_pillow_imagemagick_then_chrome(self):
        found = raster.candidates(
            self.which("chromium", "convert", "magick", "inkscape", "rsvg-convert"),
            has_cairosvg=lambda: True,
            has_pillow=lambda: True,
            exists=lambda p: False,
            system="Linux",
        )
        self.assertEqual(
            [c.name for c in found],
            ["cairosvg", "rsvg-convert", "inkscape", "pillow", "magick", "convert", "chrome"],
        )

    def test_windows_convert_is_not_imagemagick_and_chrome_is_found_by_its_path(self):
        found = raster.candidates(
            self.which("convert"),
            has_cairosvg=lambda: False,
            has_pillow=lambda: False,
            exists=lambda p: p.endswith("msedge.exe"),
            system="Windows",
        )
        self.assertEqual([c.name for c in found], ["chrome"])
        self.assertTrue(found[0].exe.endswith("msedge.exe"))

    def test_nothing_on_the_machine_means_no_candidates(self):
        self.assertEqual(
            raster.candidates(
                self.which(),
                has_cairosvg=lambda: False,
                has_pillow=lambda: False,
                exists=lambda p: False,
            ),
            [],
        )

    def test_a_failing_converter_falls_through_to_the_next(self):
        with tempfile.TemporaryDirectory() as raw:
            svg, png = Path(raw) / "a.svg", Path(raw) / "a.png"
            svg.write_text(SVG)
            convs = [
                raster.Converter("convert", "/usr/bin/convert"),
                raster.Converter("chrome", "/usr/bin/chromium"),
            ]
            run = fake_run(works=("chromium",))
            self.assertEqual(raster.convert(svg, png, converters=convs, run=run), "chrome")
            self.assertEqual(png.read_bytes(), PNG)
            chrome = run.calls[1]
            self.assertIn("--window-size=120,60", chrome)
            self.assertIn("--force-device-scale-factor=2", chrome)
            self.assertIn("-density", run.calls[0])
            self.assertIn("192", run.calls[0])

    def test_rsvg_is_asked_for_twice_the_size_on_white(self):
        with tempfile.TemporaryDirectory() as raw:
            svg, png = Path(raw) / "a.svg", Path(raw) / "a.png"
            svg.write_text(SVG)
            run = fake_run()
            raster.convert(
                svg, png, converters=[raster.Converter("rsvg-convert", "rsvg-convert")], run=run
            )
            self.assertEqual(run.calls[0][1:5], ["-z", "2", "-b", "white"])

    def test_every_converter_failing_raises_no_converter_and_leaves_no_file(self):
        with tempfile.TemporaryDirectory() as raw:
            svg, png = Path(raw) / "a.svg", Path(raw) / "a.png"
            svg.write_text(SVG)
            with self.assertRaises(raster.NoConverter) as caught:
                raster.convert(
                    svg, png, converters=[raster.Converter("convert", "convert")], run=fake_run(())
                )
            self.assertEqual(caught.exception.tried[0]["converter"], "convert")
            self.assertFalse(png.exists())
            with self.assertRaises(raster.NoConverter):
                raster.convert(svg, png, converters=[])

    def test_svg_size_reads_width_height_or_the_view_box(self):
        self.assertEqual(raster.svg_size(SVG), (120, 60))
        self.assertEqual(raster.svg_size('<svg viewBox="0 0 300.4 90">'), (300, 90))
        with self.assertRaises(ValueError):
            raster.svg_size('<svg width="50%">')

    def test_a_word_with_a_halo_is_drawn_again_without_it(self):
        text = raster.printable('<svg><text class="label halo" x="1">yes</text></svg>')
        self.assertEqual(text.count(">yes</text>"), 2)
        self.assertLess(text.index("halo"), text.index('class="label"'))

    def test_css_custom_properties_are_resolved_for_converters_without_them(self):
        text = (
            "<svg><style>:root { --ink: #111; --edge: var(--ink); }\n"
            "@media (prefers-color-scheme: dark) { :root { --ink: #eee; } }\n"
            ".a { fill: var(--ink); stroke: var(--edge); color: var(--none, red); }</style></svg>"
        )
        out = raster.printable(text)
        self.assertIn("fill: #111; stroke: #111; color: red;", out)
        self.assertNotIn("var(", out)
        self.assertEqual(raster.printable("<svg/>"), "<svg/>")

    def test_the_ask_names_the_easiest_install_for_each_system(self):
        self.assertEqual(raster.ask([], [], "Darwin")["ask"]["install"], "brew install librsvg")
        self.assertIn("librsvg2-bin", raster.ask([], [], "Linux")["ask"]["install"])
        self.assertIn("ImageMagick", raster.ask([], [], "Windows")["ask"]["install"])


class StalenessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        (self.base / "diagrams").mkdir()
        self.svg = "diagrams/FEAT-001.flow.svg"
        (self.base / self.svg).write_text(SVG)
        self.convs = [raster.Converter("rsvg-convert", "rsvg-convert")]

    def test_missing_then_fresh_then_stale_only_when_the_svg_hash_changes(self):
        self.assertEqual(raster.state(self.base, self.svg), "missing")
        made = raster.ensure(self.base, [self.svg], converters=self.convs, run=fake_run())
        self.assertEqual(made["made"], ["diagrams/FEAT-001.flow.png"])
        self.assertEqual(raster.state(self.base, self.svg), "fresh")
        record = json.loads((self.base / paths.DIAGRAM_PNG).read_text())
        self.assertEqual(
            record["pngs"]["diagrams/FEAT-001.flow.png"]["svg"], hashing.text_hash(SVG)
        )
        again = raster.ensure(self.base, [self.svg], converters=self.convs, run=fake_run())
        self.assertEqual((again["made"], again["fresh"]), ([], ["diagrams/FEAT-001.flow.png"]))
        # A fresh clone resets file dates: a recorded twin with the same SVG hash stays fresh.
        png = self.base / "diagrams/FEAT-001.flow.png"
        earlier = (self.base / self.svg).stat().st_mtime_ns - 5_000_000_000
        os.utime(png, ns=(earlier, earlier))
        self.assertEqual(raster.state(self.base, self.svg), "fresh")
        # A new SVG whose PNG is still newer on disk: the recorded hash differs.
        (self.base / self.svg).write_text(SVG.replace("#eee", "#ddd"))
        later = (self.base / self.svg).stat().st_mtime_ns + 5_000_000_000
        os.utime(png, ns=(later, later))
        self.assertEqual(raster.state(self.base, self.svg), "stale")

    def test_no_converter_leaves_the_png_and_asks_unless_skipped(self):
        made = raster.ensure(self.base, [self.svg], converters=[])
        self.assertEqual(made["left"], ["diagrams/FEAT-001.flow.png"])
        self.assertIn("install", made["ask"])
        skipped = raster.ensure(self.base, [self.svg], skip=True, converters=[])
        self.assertIsNone(skipped["ask"])
        self.assertTrue((self.base / self.svg).is_file())

    def test_a_tracker_line_names_the_attached_png_only_when_it_is_fresh(self):
        home = self.base / "features" / "general"
        text = "Before\n![Refund flow, AC-001-1](../../diagrams/FEAT-001.flow.svg)\nAfter\n"
        self.assertEqual(
            raster.embedded(text, home, self.base)[0]["png"], "diagrams/FEAT-001.flow.png"
        )
        self.assertIn("kept in the project docs", raster.for_tracker(text, home, self.base))
        raster.ensure(self.base, [self.svg], converters=self.convs, run=fake_run())
        out = raster.for_tracker(text, home, self.base)
        self.assertIn("Diagram: Refund flow, AC-001-1 (see attached FEAT-001.flow.png)", out)
        self.assertTrue(out.startswith("Before\n") and out.endswith("After\n"))
        remote = "![x](https://example.test/a.svg)\n"
        self.assertEqual(raster.for_tracker(remote, home, self.base), remote)


class RenderPngCliTests(test_workflow.WorkflowTestCase):
    def setUp(self):
        super().setUp()
        (self.root / "diagrams").mkdir(exist_ok=True)
        (self.root / "diagrams/FEAT-001.flow.svg").write_text(SVG)

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = render_diagram.main(["png", "--scope-root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def test_no_converter_exits_ask_and_keeps_the_svg(self):
        with mock.patch.object(render_diagram.raster, "candidates", return_value=[]):
            code, out, _ = self.cli("--all")
        self.assertEqual(code, 3)
        ask = json.loads(out)["ask"]
        self.assertEqual(ask["needs"], ["diagrams/FEAT-001.flow.png"])
        self.assertIn("skip", " ".join(ask["choices"]))
        self.assertFalse((self.root / "diagrams/FEAT-001.flow.png").exists())

    def test_a_converter_makes_the_png_of_one_feature(self):
        convs = [raster.Converter("rsvg-convert", "rsvg-convert")]
        with (
            mock.patch.object(render_diagram.raster, "candidates", return_value=convs),
            mock.patch.object(render_diagram.raster.subprocess, "run", fake_run()),
        ):
            code, out, err = self.cli("--feat", "FEAT-001")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["made"], ["diagrams/FEAT-001.flow.png"])
        self.assertEqual((self.root / "diagrams/FEAT-001.flow.png").read_bytes(), PNG)


class PublishPngTests(test_workflow.WorkflowTestCase):
    """A feature that embeds a diagram: its plan lists the PNG, its body names it, the Jira REST
    client uploads it."""

    def setUp(self):
        super().setUp()
        (self.root / "diagrams").mkdir(exist_ok=True)
        (self.root / "diagrams/FEAT-001.flow.svg").write_text(SVG)
        text = test_workflow.DRAFT.replace(
            "- States: default, empty, loading, error.\n",
            "- States: default, empty, loading, error.\n\nVisuals:\n"
            "- diagram — Refund flow — diagrams/FEAT-001.flow.svg\n"
            "![Refund flow](../../diagrams/FEAT-001.flow.svg)\n",
        )
        self.draft.write_text(text)
        promoted = review.promote(
            self.draft,
            "REF:FEAT-001",
            self.manifest,
            review.Evidence(
                "comment",
                "712020:aa11",
                "https://example.atlassian.net/c/1",
                review.marker_for(text, "REF:FEAT-001"),
            ),
        )
        self.draft.write_text(promoted)
        put_tasks(
            self.draft,
            "### TASK-001-1 — [backend] Implement criterion\nTraces to: AC-001-1\n"
            "Done when: criterion is verified\n",
            status="ready",
            spec_hash=hashing.draft_hash(promoted),
        )
        workspace.set_tracker(
            self.root, "REF", "jira", {"site": "https://acme.atlassian.net", "project_key": "PROJ"}
        )
        self.convs = [raster.Converter("rsvg-convert", "rsvg-convert")]

    def make_png(self):
        raster.ensure(
            self.root, ["diagrams/FEAT-001.flow.svg"], converters=self.convs, run=fake_run()
        )

    def levels(self):
        ctx = publish.context(self.root, "FEAT-001", "REF")
        return ctx, publish.confirmed_levels(ctx, "feature")

    def plan_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = publish_cli.main(
                ["plan", "--root", str(self.root), "--feat", "FEAT-001", "--scope", "REF", *argv]
            )
        return code, out.getvalue(), err.getvalue()

    def test_the_publish_finds_the_embedded_diagram(self):
        self.assertEqual(
            publish.diagrams_to_publish(self.root, "REF:FEAT-001", "feature", None),
            ["diagrams/FEAT-001.flow.svg"],
        )
        self.assertEqual(publish.diagrams_to_publish(self.root, "REF:FEAT-001", "task", None), [])

    def test_plan_asks_when_no_converter_and_goes_on_when_skipped(self):
        with mock.patch.object(raster, "candidates", return_value=[]):
            code, out, _ = self.plan_cli("--level", "feature")
            self.assertEqual(code, 3)
            self.assertIn("brew install librsvg", json.dumps(json.loads(out)))
            code, out, err = self.plan_cli("--level", "feature", "--skip-png")
        self.assertEqual(code, 0, err)
        self.assertIn("no PNG yet, not attached: diagrams/FEAT-001.flow.png", out)

    def test_plan_makes_the_png_then_lists_it_as_an_attachment(self):
        with (
            mock.patch.object(raster, "candidates", return_value=self.convs),
            mock.patch.object(raster.subprocess, "run", fake_run()),
        ):
            code, out, err = self.plan_cli("--level", "feature")
        self.assertEqual(code, 0, err)
        self.assertIn("png: made diagrams/FEAT-001.flow.png with rsvg-convert", err)
        self.assertIn("attach (upload to the issue): diagrams/FEAT-001.flow.png", out)
        _, levels = self.levels()
        self.assertEqual(levels["rows"][0]["attachments"], ["diagrams/FEAT-001.flow.png"])
        saved = writelog.writes(self.root / paths.WRITE_LOG)
        for name in ("diagrams/FEAT-001.flow.png", paths.DIAGRAM_PNG):
            self.assertEqual(saved[name][-1].skill, "ps-ship", "Finish commits it")
        # The text plan (no level) carries it too.
        code, out, _ = self.plan_cli()
        self.assertIn("diagrams/FEAT-001.flow.png", out.split("## Attachments to add")[1])

    def test_ops_list_the_png_per_issue_for_a_session_tool(self):
        self.make_png()
        _, levels = self.levels()
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = tracker_apply.main(
                [
                    "ops",
                    "--root",
                    str(self.root),
                    "--feat",
                    "FEAT-001",
                    "--scope",
                    "REF",
                    "--level",
                    "feature",
                    "--confirm",
                    f"PUBLISH REF:FEAT-001 {levels['short_hash']}",
                ]
            )
        self.assertEqual(code, 0, err.getvalue())
        data = json.loads(out.getvalue())
        op = data["operations"][0]
        self.assertEqual(op["attachments"][0]["file"], "diagrams/FEAT-001.flow.png")
        self.assertIn("cannot upload", op["upload_by_hand"])
        self.assertEqual(data["upload_by_hand"], {"REF:FEAT-001": ["diagrams/FEAT-001.flow.png"]})
        self.assertIn("Diagram: Refund flow (see attached FEAT-001.flow.png)", op["body"])
        self.assertNotIn("](../../diagrams/", op["body"])

    def test_a_stale_png_changes_the_plan_so_an_old_yes_no_longer_matches(self):
        self.make_png()
        _, before = self.levels()
        (self.root / "diagrams/FEAT-001.flow.svg").write_text(SVG.replace("#eee", "#ccc"))
        _, after = self.levels()
        self.assertNotEqual(before["short_hash"], after["short_hash"])
        self.assertEqual(after["rows"][0]["attachments_left"], ["diagrams/FEAT-001.flow.png"])

    def test_github_plan_tells_the_person_to_drag_the_png_into_a_comment(self):
        self.make_png()
        workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop"})
        _, levels = self.levels()
        text = publish.render_levels(levels)
        self.assertIn("drag each into a comment", text)
        title, body = publish.content(self.root, levels["rows"][0])
        self.assertIn("see attached FEAT-001.flow.png", body)

    def test_the_rest_client_uploads_each_png_once_against_the_mock(self):
        self.make_png()
        ctx, levels = self.levels()
        with jira_mock.MockJira() as remote:
            remote.seed("PROJ-7", {"updated": "t0"})
            port = jira_rest.JiraREST(
                site=remote.url, email="a@example.test", token="t", timeout=3, allow_http=True
            )
            log = ctx.base / paths.WRITE_LOG
            first = publish.attach_jira(ctx.base, levels, {"REF:FEAT-001": "PROJ-7"}, port, log)
            self.assertEqual(first, {"attached": ["PROJ-7: FEAT-001.flow.png"]})
            self.assertEqual(remote.attachments[0]["filename"], "FEAT-001.flow.png")
            self.assertEqual(remote.attachments[0]["data"], PNG)
            self.assertIn(b"image/png", remote.attachments[0]["body"])
            again = publish.attach_jira(ctx.base, levels, {"REF:FEAT-001": "PROJ-7"}, port, log)
            self.assertEqual(again, {"already_there": ["PROJ-7: FEAT-001.flow.png"]})
            self.assertEqual(len(remote.attachments), 1)
        self.assertIn("attach", log.read_text())

    def test_record_with_jira_uploads_after_the_keys_are_recorded(self):
        self.make_png()
        _, levels = self.levels()
        token = f"PUBLISH REF:FEAT-001 {levels['short_hash']}"
        with jira_mock.MockJira() as remote:
            remote.seed("PROJ-7", {"updated": "t0"})
            env = {
                "PLAINSTORY_JIRA_SITE": remote.url,
                "PLAINSTORY_JIRA_EMAIL": "a@example.test",
                "PLAINSTORY_JIRA_TOKEN": "t",
            }
            real = jira_rest.JiraREST

            def local(*a, **k):
                return real(*a, allow_http=True, **k)

            out = io.StringIO()
            with (
                mock.patch.dict(os.environ, env),
                mock.patch.object(jira_rest, "JiraREST", local),
                redirect_stdout(out),
                redirect_stderr(io.StringIO()),
            ):
                code = tracker_apply.main(
                    [
                        "record",
                        "--root",
                        str(self.root),
                        "--feat",
                        "FEAT-001",
                        "--scope",
                        "REF",
                        "--level",
                        "feature",
                        "--confirm",
                        token,
                        "--key",
                        "REF:FEAT-001=PROJ-7",
                        "--jira",
                    ]
                )
            self.assertEqual(code, 0, out.getvalue())
            self.assertEqual(json.loads(out.getvalue())["attached"], ["PROJ-7: FEAT-001.flow.png"])
            self.assertEqual(len(remote.attachments), 1)

    def test_record_without_rest_lists_the_pngs_to_upload_by_hand(self):
        self.make_png()
        _, levels = self.levels()
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = tracker_apply.main(
                [
                    "record",
                    "--root",
                    str(self.root),
                    "--feat",
                    "FEAT-001",
                    "--scope",
                    "REF",
                    "--level",
                    "feature",
                    "--confirm",
                    f"PUBLISH REF:FEAT-001 {levels['short_hash']}",
                    "--key",
                    "REF:FEAT-001=PROJ-7",
                ]
            )
        self.assertEqual(code, 0)
        self.assertEqual(
            json.loads(out.getvalue())["upload_by_hand"], {"PROJ-7": ["diagrams/FEAT-001.flow.png"]}
        )

    def test_the_rest_feature_operations_upload_the_png_after_the_create(self):
        self.make_png()
        ctx = publish.context(self.root, "FEAT-001", "REF")
        ops = publish.operations(ctx, "create", {}, "NEW", "", ["diagrams/FEAT-001.flow.png"])
        self.assertEqual([o.kind for o in ops], ["create", "set_property", "attach"])
        self.assertEqual(ops[-1].payload["key"], "$created")
        self.assertEqual(publish.substitute(ops[-1], "PROJ-9").payload["key"], "PROJ-9")


if __name__ == "__main__":
    unittest.main()


class StaticStyleTests(unittest.TestCase):
    def test_page_only_style_is_dropped_so_static_converters_draw_the_picture(self):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg"><style>\n:root {\n    --ps-ink: #111;\n}\n'
            "svg {\n    display: block;\n    height: auto;\n}\n"
            "@media (prefers-color-scheme: dark) {\n    :root { --ps-ink: #eee; }\n}\n"
            "@keyframes ps-pop{0%{opacity:0}100%{opacity:1}}\n"
            ".label {\n    fill: var(--ps-ink);\n}\n</style></svg>"
        )
        out = raster.printable(svg)
        self.assertIn("fill: #111;", out)
        self.assertNotIn("@media", out)
        self.assertNotIn("@keyframes", out)
        self.assertNotIn("height: auto", out)
