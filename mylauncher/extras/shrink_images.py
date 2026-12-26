"""
shrink_images.py - lighten the image files of your Hugo site that are above a size limit, WITHOUT visible loss (Step 20.66).

Started by `ml shrink-images` with your myPython toolkit's python (that environment has Pillow). Run it by hand with:
    <toolkit>/.venv/bin/python extras/shrink_images.py --toolkit <toolkit> [--apply] [--limit-mb 1.0] [--min-psnr 40] [PATH ...]

THE IDEA, in four rules.
  1. Only files ABOVE the limit (default 1 MB) are touched. Nothing else is ever opened for writing.
  2. A candidate is accepted only if (a) it is not bigger than the limit and (b) it still looks like the original: its PSNR against the
     original is at least --min-psnr dB. PSNR ("peak signal to noise ratio") measures how far the pixels moved: 40 dB or more means the
     differences are below what the eye notices; 30 dB shows. Lossless results (PNG) have no difference at all (shown as "identical").
  3. The attempts go from the BEST quality downwards and stop at the first one that fits the limit. If even the lowest allowed attempt does not
     fit, or does not look like the original, the file is LEFT ALONE and the report says why. Quality is never traded for size.
  4. Without --apply nothing is written (a dry run that shows exactly what would happen). With --apply the original is first copied to the
     backup folder (same relative path), then replaced; the folder you synchronise with your Arch server never gets a half-written file
     (the new file is written next to the old one and renamed over it).

WHAT IS TRIED.   JPEG: re-encode at quality 95, 92, 90, 88, 85 (optimised, progressive, same colour profile and EXIF).   PNG: lossless
recompression only (no colour reduction, never a conversion to another format, because that would change the file name your pages use).
WEBP: quality 95, 90, 85.   Other formats are only reported.   Dimensions are never changed.

This file is plain Python + Pillow; the functions are small and are tested with generated pictures.
"""

from __future__ import annotations

import argparse
import io
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import site_content as SC  # noqa: E402  (find_heavy_images, human_size)

JPEG_QUALITIES = (95, 92, 90, 88, 85)
WEBP_QUALITIES = (95, 90, 85)
DEFAULT_LIMIT_MB = 1.0
DEFAULT_MIN_PSNR = 40.0


def psnr(a, b) -> float:
    """PSNR in dB between two Pillow images of the same size (all channels, alpha included). `math.inf` when they are identical."""
    from PIL import ImageChops, ImageStat

    a, b = a.convert("RGBA"), b.convert("RGBA")
    if a.size != b.size:
        return 0.0
    rms = ImageStat.Stat(ImageChops.difference(a, b)).rms
    mean_square = sum(x * x for x in rms) / len(rms)
    return math.inf if mean_square == 0 else 20 * math.log10(255 / math.sqrt(mean_square))


def attempts(image, kind: str):
    """Yield (label, encoded bytes) from the best quality downwards. Encoding errors skip that attempt (never crash)."""
    from PIL import Image

    def encode(fmt, **options):
        """Encode `image` in memory with Pillow and return the bytes."""
        buffer = io.BytesIO()
        image.save(buffer, fmt, **options)
        return buffer.getvalue()

    extra = {key: image.info[key] for key in ("icc_profile", "exif") if image.info.get(key)}
    if kind == "jpeg":
        source = image if image.mode in ("RGB", "L", "CMYK") else image.convert("RGB")
        for quality in JPEG_QUALITIES:
            try:
                yield f"JPEG quality {quality}", _jpeg(source, quality, extra)
            except (OSError, ValueError):
                continue
    elif kind == "png":
        try:
            yield "PNG lossless recompression", encode("PNG", optimize=True, compress_level=9, **({"icc_profile": extra["icc_profile"]} if "icc_profile" in extra else {}))
        except (OSError, ValueError):
            return
    elif kind == "webp":
        for quality in WEBP_QUALITIES:
            try:
                yield f"WebP quality {quality}", encode("WEBP", quality=quality, method=6, **extra)
            except (OSError, ValueError):
                continue


def _jpeg(image, quality: int, extra: dict) -> bytes:
    """Encode a converted image as JPEG (used when the original has an alpha channel or a palette)."""
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality, optimize=True, progressive=True, **extra)
    return buffer.getvalue()


def kind_of(path: Path) -> str:
    """'jpeg', 'png', 'webp' or '' (not supported) from the file name."""
    return {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}.get(path.suffix.lower(), "")


def plan(path: Path, limit: int, min_psnr: float) -> dict:
    """Decide what to do with ONE file; writes nothing.

    Returns {"path", "before", "status", "label", "after", "psnr", "data", "note"}; status is one of
      "shrink"   a candidate fits the limit and looks like the original (data = its bytes)
      "keep"     nothing fits without visible loss (note says what was best)
      "skip"     not a supported kind, or not readable
    """
    from PIL import Image

    before = path.stat().st_size
    result = {"path": str(path), "before": before, "status": "skip", "label": "", "after": before, "psnr": None, "data": None, "note": ""}
    kind = kind_of(path)
    if not kind:
        result["note"] = f"{path.suffix or 'this'} files are only reported, never changed"
        return result
    try:
        with Image.open(path) as opened:
            opened.load()
            image = opened.copy()
            image.info.update({k: v for k, v in opened.info.items() if k in ("icc_profile", "exif")})
            if getattr(opened, "is_animated", False):
                result["note"] = "animated file: not changed"
                return result
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        result["note"] = f"cannot be read ({type(exc).__name__})"
        return result
    best_note = "no attempt produced a smaller file"
    result["status"] = "keep"
    for label, data in attempts(image, kind):
        if len(data) >= before:
            best_note = f"{label} is not smaller than the original ({SC.human_size(len(data))})"
            continue
        with Image.open(io.BytesIO(data)) as again:
            again.load()
            score = psnr(image, again)
        if score < min_psnr:
            best_note = f"{label} would reach {SC.human_size(len(data))} but only {score:.1f} dB (needs {min_psnr:g}): visible loss, so left alone"
            break  # lower qualities only get worse
        if len(data) <= limit:
            result.update(status="shrink", label=label, after=len(data), psnr=score, data=data, note="")
            return result
        best_note = f"best without visible loss: {label}, {SC.human_size(len(data))}, still above the limit"
    result["note"] = best_note
    return result


def apply_plan(item: dict, root: Path, backup: Path) -> str:
    """Back the original up under `backup` (same relative path), then replace it. Returns '' when done or the problem as a sentence."""
    path = Path(item["path"])
    try:
        relative = path.relative_to(root)
    except ValueError:
        relative = Path(path.name)
    target = Path(backup) / relative
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():  # an older backup of the same file is kept, the new one gets a number
            number = 2
            while target.with_name(f"{target.stem}.{number}{target.suffix}").exists():
                number += 1
            target = target.with_name(f"{target.stem}.{number}{target.suffix}")
        shutil.copy2(path, target)
        if target.stat().st_size != path.stat().st_size:
            return "the backup copy has a different size: the file was NOT replaced"
        handle, temporary = tempfile.mkstemp(prefix=".shrink-", suffix=path.suffix, dir=path.parent)
        with os.fdopen(handle, "wb") as out:
            out.write(item["data"])
        shutil.copymode(path, temporary)
        os.replace(temporary, path)
    except OSError as exc:
        return f"could not write: {exc}"
    return ""


def collect(root: Path, paths: list, limit: int) -> list:
    """The files to look at: the given files/folders, or every heavy image of static/, assets/ and content/. Biggest first."""
    if not paths:
        return [root / name for name, _ in SC.find_heavy_images(root, limit)["heavy"]]
    found = []
    for given in paths:
        given = Path(given).expanduser()
        if given.is_dir():
            for dirpath, dirnames, filenames in os.walk(given):
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                found += [Path(dirpath) / n for n in filenames if n.lower().endswith(SC.IMAGE_EXTS) and not n.startswith(".")]
        elif given.is_file():
            found.append(given)
    return sorted({f for f in found if f.stat().st_size > limit}, key=lambda f: (-f.stat().st_size, str(f)))


def build_parser() -> argparse.ArgumentParser:
    """The command line of the script."""
    parser = argparse.ArgumentParser(prog="shrink_images.py", description="lighten the heavy image files of your Hugo site without visible loss")
    parser.add_argument("paths", nargs="*", help="files or folders (default: every image above the limit in static/, assets/ and content/)")
    parser.add_argument("--toolkit", default=".", help="folder of the myPython toolkit (to find HUGO_ROOT)")
    parser.add_argument("--root", default="", help="the Hugo site folder (default: HUGO_ROOT of the toolkit)")
    parser.add_argument("--limit-mb", type=float, default=DEFAULT_LIMIT_MB, help=f"files above this size are shrunk (default {DEFAULT_LIMIT_MB:g})")
    parser.add_argument("--min-psnr", type=float, default=DEFAULT_MIN_PSNR, help=f"the quality guard in dB (default {DEFAULT_MIN_PSNR:g}; higher = stricter)")
    parser.add_argument("--apply", action="store_true", help="really replace the files (without it nothing is written)")
    parser.add_argument("--backup", default="~/macOS/docs/Temporal/originals", help="where the originals are copied before they are replaced")
    return parser


def main(argv=None, out=print) -> int:
    """Run. Exit 0 = done (or nothing to do), 1 = some file could not be written, 2 = cannot start."""
    args = build_parser().parse_args(argv)
    try:
        import PIL  # noqa: F401
    except ImportError:
        out("shrink_images: Pillow is not installed in this python. Run it with your toolkit's python (~/macOS/myPython/.venv/bin/python) or: pip install Pillow")
        return 2
    root = Path(args.root).expanduser() if args.root else None
    if root is None:
        try:
            from check_website import load_toolkit

            root = Path(load_toolkit(Path(args.toolkit))[0]().hugo_root).expanduser()
        except Exception as exc:  # the toolkit is the user's code: any failure is explained, not shown as a traceback
            out(f"shrink_images: cannot read HUGO_ROOT from your toolkit ({type(exc).__name__}: {exc}). Use --root FOLDER.")
            return 2
    if not root.is_dir():
        out(f"shrink_images: the site folder {root} does not exist (is the synchronised disk mounted?).")
        return 2
    limit = int(args.limit_mb * 1_000_000)
    files = collect(root, args.paths, limit)
    mode = "APPLY: files will be replaced (originals saved in " + str(Path(args.backup).expanduser()) + ")" if args.apply else "DRY RUN: nothing is written (add --apply to do it)"
    out(f"{len(files)} image file(s) above {args.limit_mb:g} MB in {root}.  Quality guard: {args.min_psnr:g} dB.  {mode}\n")
    saved, problems, counts = 0, 0, {"shrink": 0, "keep": 0, "skip": 0}
    for number, path in enumerate(files, 1):
        item = plan(path, limit, args.min_psnr)
        counts[item["status"]] += 1
        name = str(path.relative_to(root)) if root in path.parents else str(path)
        if item["status"] == "shrink":
            quality = "identical pixels" if item["psnr"] == math.inf else f"{item['psnr']:.1f} dB"
            line = f"  ✓ {SC.human_size(item['before'])} -> {SC.human_size(item['after'])}  {name}  ({item['label']}, {quality})"
            if args.apply:
                problem = apply_plan(item, root, Path(args.backup).expanduser())
                if problem:
                    problems += 1
                    line = f"  ✗ {name}: {problem}"
                else:
                    saved += item["before"] - item["after"]
            else:
                saved += item["before"] - item["after"]
            out(line)
        else:
            out(f"  – {SC.human_size(item['before'])}  {name}: {item['note']}")
    verb = "saved" if args.apply else "would save"
    out(f"\n{counts['shrink']} shrunk, {counts['keep']} left alone (no lossless way to fit), {counts['skip']} skipped; {verb} {SC.human_size(saved)}.")
    if counts["shrink"] and not args.apply:
        out("Looks right? Run again with --apply. Then `ml check-website` shows the new weights.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
