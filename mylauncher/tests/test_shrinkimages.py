"""Step 20.66: image weight check, `ml shrink-images` (extras/shrink_images.py) and the squirrel filter. Generated pictures in temporary folders only.

Run alone:  cd tests && python3 -m unittest test_shrinkimages
"""

import dataclasses
import math
import sys
import tempfile
import types
import unittest
from pathlib import Path

import support
import mylauncher as M
import myconfig

sys.path.insert(0, str(Path(M.__file__).resolve().parent.parent / "extras"))
import site_content as SC  # noqa: E402
import shrink_images as SI  # noqa: E402

try:
    from PIL import Image
except ImportError:  # the cloud test machine has Pillow; a machine without it skips the picture tests
    Image = None


@unittest.skipIf(Image is None, "Pillow is not installed")
class Shrink(unittest.TestCase):
    """Tests of shrink_images.py with generated pictures (test_shrinkimages.py)."""

    def setUp(self):
        """A fake site folder with static/img and a backup folder, and three pictures: a big flat PNG, a noisy PNG, a smooth JPEG saved at quality 100."""
        self.tmp = Path(tempfile.mkdtemp())
        self.root, self.backup = self.tmp / "site", self.tmp / "bk"
        folder = self.root / "static" / "img"
        folder.mkdir(parents=True)
        Image.new("RGB", (2000, 2000), (250, 250, 250)).save(folder / "flat.png", compress_level=0)
        Image.effect_noise((1200, 1200), 80).convert("RGB").save(folder / "noise.png")
        smooth = Image.new("RGB", (1600, 1200))
        pixels = smooth.load()
        for y in range(1200):
            for x in range(1600):
                pixels[x, y] = (int(127 + 120 * math.sin(x / 90)) & 255, int(127 + 120 * math.sin(y / 70)) & 255, (x * y // 9000) & 255)
        smooth.save(folder / "photo.jpg", quality=100, subsampling=0)
        self.folder = folder

    def run_cli(self, *extra):
        """Run main() collecting the printed lines; returns (exit code, text)."""
        lines = []
        code = SI.main(["--root", str(self.root), "--backup", str(self.backup), *extra], out=lines.append)
        return code, "\n".join(lines)

    def test_dry_run_writes_nothing(self):
        """Checks: without --apply every file keeps its size and the backup folder does not exist."""
        before = {p.name: p.stat().st_size for p in self.folder.iterdir()}
        code, text = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("DRY RUN", text)
        self.assertIn("would save", text)
        self.assertEqual(before, {p.name: p.stat().st_size for p in self.folder.iterdir()})
        self.assertFalse(self.backup.exists())

    def test_apply_shrinks_backs_up_and_keeps_quality(self):
        """Checks: flat.png is lossless (identical pixels), photo.jpg fits under 1 MB at >= 40 dB, noise.png is left alone; originals are in the backup."""
        flat_before = Image.open(self.folder / "flat.png").convert("RGB").tobytes()
        photo_before = Image.open(self.folder / "photo.jpg").convert("RGB")
        sizes = {p.name: p.stat().st_size for p in self.folder.iterdir()}
        code, text = self.run_cli("--apply", "--limit-mb", "0.5")
        self.assertEqual(code, 0, text)
        self.assertEqual(Image.open(self.folder / "flat.png").convert("RGB").tobytes(), flat_before)
        self.assertLess((self.folder / "flat.png").stat().st_size, 500_000)
        self.assertLess((self.folder / "photo.jpg").stat().st_size, 500_000)
        self.assertGreaterEqual(SI.psnr(photo_before, Image.open(self.folder / "photo.jpg")), 40)
        self.assertEqual((self.folder / "noise.png").stat().st_size, sizes["noise.png"])
        self.assertEqual((self.backup / "static" / "img" / "flat.png").stat().st_size, sizes["flat.png"])
        self.assertEqual((self.backup / "static" / "img" / "photo.jpg").stat().st_size, sizes["photo.jpg"])
        self.assertFalse((self.backup / "static" / "img" / "noise.png").exists())
        self.assertEqual([p.name for p in self.folder.iterdir() if p.name.startswith(".shrink")], [])

    def test_a_strict_guard_leaves_the_jpeg_alone(self):
        """Checks: with an impossible --min-psnr no lossy attempt is accepted and the line says visible loss; the file is unchanged."""
        before = (self.folder / "photo.jpg").read_bytes()
        code, text = self.run_cli("--apply", "--limit-mb", "0.2", "--min-psnr", "80")
        self.assertIn("visible loss", text)
        self.assertEqual((self.folder / "photo.jpg").read_bytes(), before)

    def test_psnr_of_identical_pictures_is_infinite_and_of_different_ones_is_finite(self):
        """Checks: psnr() is inf for equal images and a lower number for a changed one."""
        a = Image.new("RGB", (8, 8), (10, 10, 10))
        b = Image.new("RGB", (8, 8), (30, 10, 10))
        self.assertEqual(SI.psnr(a, a.copy()), math.inf)
        self.assertTrue(10 < SI.psnr(a, b) < 40)
        self.assertEqual(SI.psnr(a, Image.new("RGB", (9, 8))), 0.0)

    def test_unsupported_and_unreadable_files_are_reported_not_changed(self):
        """Checks: a .gif is only reported; a broken .jpg is 'cannot be read'; neither crashes."""
        gif = self.folder / "x.gif"
        Image.new("P", (4, 4)).save(gif)
        broken = self.folder / "broken.jpg"
        broken.write_bytes(b"not a picture")
        self.assertEqual(SI.plan(gif, 1, 40)["status"], "skip")
        item = SI.plan(broken, 1, 40)
        self.assertEqual(item["status"], "skip")
        self.assertIn("cannot be read", item["note"])


class Weight(unittest.TestCase):
    """The weight check of check-website and the squirrel filter (test_shrinkimages.py)."""

    def test_heavy_images_are_found_biggest_first(self):
        """Checks: only image files above the limit in static/assets/content are listed, biggest first; other files and hidden folders are ignored."""
        root = Path(tempfile.mkdtemp())
        for name, size in (("static/a.jpg", 3000), ("content/x/b.PNG", 5000), ("assets/c.webp", 100), ("static/d.txt", 9000), ("themes/e.jpg", 9000), ("static/.hid/f.jpg", 9000)):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_bytes(b"x" * size)
        found = SC.find_heavy_images(root, 1000)
        self.assertEqual(found["heavy"], [("content/x/b.PNG", 5000), ("static/a.jpg", 3000)])
        self.assertEqual(found["total"], 3)
        self.assertEqual((SC.human_size(2_400_000), SC.human_size(411_000)), ("2.4 MB", "411 KB"))

    def test_the_squirrel_filter_removes_only_the_named_rule(self):
        """Checks: table rows and heading sections of image-file-size-warn go; image-file-size and other lines stay; the count is right."""
        text = "# R\n## image-file-size-warn\nstuff\nmore\n## other\nkeep\n| image-file-size-warn | ! warn | 229 images |\n| image-file-size | fail | 6 |\n"
        new, removed = SC.hide_squirrel_rules(text)
        self.assertEqual(new, "# R\n## other\nkeep\n| image-file-size | fail | 6 |\n")
        self.assertEqual(removed, 4)
        self.assertEqual(SC.hide_squirrel_rules("nothing here\n"), ("nothing here\n", 0))

    def test_the_filter_removes_whole_details_blocks_in_the_real_report_format(self):
        """Checks: squirrel v0.0.199 layout: the table row AND the whole <details> block (list included) of image-file-size-warn go; the 1 MB rule block stays whole."""
        text = ("| image-file-size | X fail | 6 image(s) exceed 1.0 MB |\n| image-file-size-warn | ! warn | 229 image(s) exceed 200.0 KB |\n\n"
                "<details><summary><strong>image-file-size:</strong> 1 item(s)</summary>\n\n- [big.jpg (2 MB)](http://x/big.jpg)\n  - from: [/a/](http://x/a/)\n\n</details>\n\n"
                "<details><summary><strong>image-file-size-warn:</strong> 85 page(s) affected</summary>\n\n- [/p1/](http://x/p1/)\n- [/p2/](http://x/p2/)\n\n</details>\n\n"
                "<details><summary><strong>image-file-size-warn:</strong> 229 item(s)</summary>\n\n- [small.jpg (276 KB)](http://x/s.jpg)\n  - from: [/p1/](http://x/p1/)\n\n</details>\n\n---\n### Next\n")
        new, removed = SC.hide_squirrel_rules(text)
        self.assertNotIn("warn", new)
        self.assertNotIn("/p1/", new)
        self.assertIn("big.jpg", new)
        self.assertEqual(new.count("<details>"), new.count("</details>"))
        self.assertTrue(new.endswith("---\n### Next\n"))
        self.assertEqual(removed, text.count("\n") - new.count("\n"))

    def test_the_longer_ignore_list_hides_tutorial_rules_but_keeps_real_ones(self):
        """Checks: Step 20.74 rules (rows and <details> blocks) go; a real rule (alt-text-missing) and a rule with a similar name stay; the score is untouched."""
        text = ("**Overall** | **87/100 (B)**\n| placeholder-content | ! warn | x |\n| word-count | ! warn | thin |\n| word-count-extra | ! warn | keep |\n| alt-text-missing | ! warn | 3 |\n\n"
                "<details><summary><strong>placeholder-content:</strong> 30 page(s)</summary>\n\n- [/a/](http://x/a/)\n\n</details>\n\n"
                "<details><summary><strong>alt-text-missing:</strong> 3 page(s)</summary>\n\n- [/b/](http://x/b/)\n\n</details>\n")
        new, removed = SC.hide_squirrel_rules(text)
        self.assertIn("87/100", new)
        self.assertIn("alt-text-missing | ! warn", new)
        self.assertIn("word-count-extra", new)
        self.assertNotIn("placeholder-content", new)
        self.assertNotIn("| word-count |", new)
        self.assertEqual(new.count("<details>"), new.count("</details>"))
        self.assertGreater(removed, 5)

    def test_run_squirrel_cleans_its_report(self):
        """Checks: after a (fake) squirrel run the report file has no image-file-size-warn line and the result says how many were left out."""
        out = Path(tempfile.mkdtemp()) / "r-squirrel.md"

        def fake(command, **kwargs):
            """Pretend to be squirrel: write a report with one warn row and one fail row."""
            out.write_text("| image-file-size-warn | ! warn | 229 |\n| image-file-size | fail | 6 |\n", encoding="utf-8")
            return types.SimpleNamespace(returncode=0)

        result = SC.run_squirrel("http://x", out, runner=fake, which=lambda name: "/bin/squirrel")
        self.assertEqual(result["hidden"], 1)
        self.assertEqual(out.read_text(encoding="utf-8"), "| image-file-size | fail | 6 |\n")


class Command(unittest.TestCase):
    """`ml shrink-images` and the launcher rows (test_shrinkimages.py)."""

    def setUp(self):
        """A fake toolkit (empty myconfig.py and .venv/bin/python) and a configuration pointing at it."""
        self.tmp = Path(tempfile.mkdtemp())
        self.toolkit = self.tmp / "myPython"
        (self.toolkit / ".venv" / "bin").mkdir(parents=True)
        (self.toolkit / ".venv" / "bin" / "python").write_text("")
        (self.toolkit / "myconfig.py").write_text("")
        base = myconfig.parse_config(support.good_config(), Path("x"))
        self.config = dataclasses.replace(base, paths={"macos": str(self.tmp), "mypython": str(self.toolkit)})

    def args(self, **kw):
        """The parsed arguments of `ml shrink-images`."""
        base = dict(paths=[], limit_mb=1.0, min_psnr=40.0, apply=False, backup="", toolkit="")
        base.update(kw)
        return types.SimpleNamespace(**base)

    def test_the_command_is_built_and_apply_is_only_passed_when_asked(self):
        """Checks: toolkit python runs extras/shrink_images.py with the limit, the guard and the backup from the setting; --apply only on request."""
        seen = []
        runner = lambda command, cwd: seen.append(command) or types.SimpleNamespace(returncode=0)  # noqa: E731
        self.assertEqual(M.cmd_shrink_images(self.args(), self.config, runner=runner), 0)
        command = seen[0]
        self.assertTrue(command[1].endswith("extras/shrink_images.py"))
        self.assertNotIn("--apply", command)
        self.assertEqual(command[command.index("--backup") + 1], self.config.shrink_images_backup)
        M.cmd_shrink_images(self.args(apply=True, paths=["/p"], limit_mb=0.5), self.config, runner=runner)
        self.assertIn("--apply", seen[1])
        self.assertEqual((seen[1][-1], seen[1][seen[1].index("--limit-mb") + 1]), ("/p", "0.5"))

    def test_a_missing_toolkit_exits_2(self):
        """Checks: no toolkit -> exit 2 and the runner is never called."""
        config = dataclasses.replace(self.config, paths={"macos": str(self.tmp), "mypython": str(self.tmp / "nope")})
        self.assertEqual(M.cmd_shrink_images(self.args(), config, runner=lambda *a: self.fail("must not run")), 2)

    def test_the_launcher_has_a_look_row_and_a_do_row(self):
        """Checks: `shrink images` gives two rows: the first has no --apply, the second has it; `shrink-images` is normalised."""
        rows = M.tool_items(self.config, "shrink_images", "")
        self.assertEqual(len(rows), 2)
        self.assertNotIn("--apply", rows[0].target)
        self.assertIn("--apply", rows[1].target)
        self.assertEqual(M.normalize_query("shrink images x"), "shrink_images x")

    def test_the_website_command_passes_the_image_limit_only_when_changed(self):
        """Checks: --image-limit-mb is passed to check_website.py only when it is not the default 1.0."""
        (self.toolkit / "content_links.py").write_text("")
        (self.toolkit / "content_images.py").write_text("")
        seen = []
        runner = lambda command, cwd: seen.append(command) or types.SimpleNamespace(returncode=0)  # noqa: E731
        args = types.SimpleNamespace(toolkit="", section="", report="", online_url="", limit=0, show_ok=False, include_drafts=False, no_online=False,
                                     no_frontmatter=False, no_build=False, squirrel=False, hugo="", squirrel_pages=0, image_limit_mb=1.0)
        M.cmd_check_website(args, self.config, runner=runner)
        self.assertNotIn("--image-limit-mb", seen[0])
        args.image_limit_mb = 2.0
        M.cmd_check_website(args, self.config, runner=runner)
        self.assertEqual(seen[1][seen[1].index("--image-limit-mb") + 1], "2")


if __name__ == "__main__":
    unittest.main()
