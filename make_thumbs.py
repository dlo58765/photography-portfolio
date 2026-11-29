"""Generate thumbnails, per-chapter manifests, and inline them into the HTML.

Accepts .jpg / .jpeg / .png / .heic (HEIC requires the `pillow-heif` pip
package — the script prints a hint and skips HEIC files if it's missing).

For every image found in each chapter folder:
  - writes a downscaled JPEG to <folder>/thumbs/<stem>.jpg (max 1600px on
    the long edge, quality 82). cover.jpg / cover.png / cover.heic get the
    larger 2400px "hero" size.
  - for every non-cover frame, also writes <stem>.md.jpg (max 1200px) so
    phones can pick a smaller file through srcset.
  - for JPG/PNG originals heavier than 3MB, writes <stem>.lg.jpg (max
    2560px) and the lightbox uses that instead of the original.
  - for HEIC originals, ALSO writes a full-resolution JPEG next to the
    thumb at <folder>/thumbs/<stem>.full.jpg — browsers can't display HEIC,
    so the lightbox needs a JPEG copy.
  - JPG/PNG originals are used as-is for the lightbox (their real file
    path is stored in the manifest).
  - reads shutter / aperture / ISO / focal length from the original's EXIF
    for the lightbox (left out when the photo has no EXIF).

Optional <chapter>/captions.json maps photo file names to a short title,
e.g. {"DSC06866.JPG": "Harbour at dusk"}. The title is the lightbox
caption and the image's alt text; photos without one show "Frame NN".

Then writes each chapter's manifest.json and injects a combined
window.<VAR>_MANIFESTS object into each HTML target between
MANIFEST_BEGIN / MANIFEST_END markers, so the page renders under file://
without a fetch.

Structure the tool now expects:
    Norway/
      cover.jpg                 <- series cover (optional)
      tromso/
        cover.jpg               <- chapter cover (optional)
        anything.jpg
        IMG_4321.HEIC
        sunset.png
        ...
        thumbs/                 <- generated (all .jpg)
        manifest.json           <- generated

Re-run this anytime you add / rename / delete photos. Existing thumbs are
overwritten only if the source file is newer than the thumb, and thumbs
whose source photo has been deleted are removed.
"""

import json
import re
import sys
from pathlib import Path

# --- Dependency check ------------------------------------------------------
# Pillow (imported as PIL) is required. If the user runs this in a Python
# environment that doesn't have it, print an install command they can copy
# and paste — using THIS interpreter's path so multi-Python setups on
# Windows (Store Python vs python.org vs venv) install into the right one.
try:
    from PIL import Image, ImageOps
except ImportError:
    py = sys.executable
    print("ERROR: Pillow is not installed for this Python.\n")
    print(f"       Current Python: {py}")
    print( "       Install it with:\n")
    print(f'         "{py}" -m pip install Pillow\n')
    print("       (Optional, to also handle .heic photos:)")
    print(f'         "{py}" -m pip install pillow-heif\n')
    sys.exit(1)

# Optional HEIC support. Falls back to a warning instead of crashing so
# people without the extra dep can still process jpg/png.
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIC_OK = True
except ImportError:
    HEIC_OK = False

ROOT = Path(__file__).parent
SOURCE_DIRS = ["Norway", "Iceland", "austria", "shanghai"]

# Which HTML files should have their inline manifest block rewritten,
# and which folder each one pulls from.
INLINE_TARGETS = {
    "norway.html":  ("Norway",  "NORWAY_MANIFESTS"),
    "iceland.html": ("Iceland", "ICELAND_MANIFESTS"),
    "austria.html": ("austria", "AUSTRIA_MANIFESTS"),
    "shanghai.html": ("shanghai", "SHANGHAI_MANIFESTS"),
}

# Accepted source extensions (case-insensitive). Everything else is ignored.
JPEG_EXTS = {".jpg", ".jpeg"}
PNG_EXT   = ".png"
HEIC_EXTS = {".heic", ".heif"}
ALL_EXTS  = JPEG_EXTS | {PNG_EXT} | HEIC_EXTS

# cover.* is the series / chapter cover. cover-portrait.* is an optional
# vertical version a page can swap in on portrait screens (phones): it gets
# the same hero-sized thumb as the cover and is never listed as a frame.
COVER_STEMS = {"cover", "cover-portrait"}

THUMB_MAX  = 1600     # px on the long edge — grid tiles
MEDIUM_MAX = 1200     # px on the long edge — phone-sized srcset candidate
HERO_MAX   = 2400     # px on the long edge — cover.* for hero background
LARGE_MAX  = 2560     # px on the long edge — lightbox copy of heavy originals
HEAVY_BYTES = 3 * 1024 * 1024   # originals above this get a .lg.jpg
QUALITY    = 82


def save_jpeg(im: Image.Image, dst: Path, max_edge: int) -> None:
    """Downscale (if needed) and write `im` as JPEG to `dst`."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    if max(im.size) > max_edge:
        im.thumbnail((max_edge, max_edge), Image.LANCZOS)
    im.save(dst, "JPEG", quality=QUALITY, optimize=True, progressive=True)


def newer(src: Path, dst: Path) -> bool:
    return not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime


def orientation_of(w: int, h: int) -> str:
    """Bucket into one of three shapes the grid layout uses.

    ratio = w / h
      > 1.15  -> "wide"      (clearly landscape)
      < 0.87  -> "portrait"  (clearly vertical)
      else    -> "square"    (near-square / anything ambiguous)
    """
    if h == 0:
        return "square"
    r = w / h
    if r > 1.15:
        return "wide"
    if r < 0.87:
        return "portrait"
    return "square"


def read_dims(path: Path) -> tuple[int, int] | None:
    """Return (width, height) honoring EXIF orientation; None if unreadable."""
    try:
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            return im.size
    except Exception:
        return None


def header_width(path: Path) -> int:
    """Display width honoring EXIF orientation, from the header only (fast
    even for 20MB originals). 0 if unreadable."""
    try:
        with Image.open(path) as im:
            w, h = im.size
            if im.getexif().get(0x0112, 1) in (5, 6, 7, 8):   # rotated 90/270
                w, h = h, w
            return w
    except Exception:
        return 0


def shot_info(path: Path) -> str:
    """'1/250s · f/8 · ISO 100 · 35mm' from EXIF; '' if the photo has none.
    Focal length is the 35mm equivalent when the camera records it (phones
    store a ~7mm actual focal length otherwise)."""
    try:
        with Image.open(path) as im:
            exif = im.getexif().get_ifd(0x8769)   # Exif sub-IFD
    except Exception:
        return ""
    parts = []
    t = exif.get(0x829A)                          # ExposureTime
    if t and float(t) > 0:
        t = float(t)
        n = 1 / t
        if t < 1 and abs(n - round(n)) < 0.05:
            parts.append(f"1/{round(n)}s")
        else:
            parts.append(f"{t:.1f}".rstrip("0").rstrip(".") + "s")
    f = exif.get(0x829D)                          # FNumber
    if f and float(f) > 0:
        parts.append(f"f/{round(float(f), 1):g}")
    iso = exif.get(0x8827)                        # ISOSpeedRatings
    if isinstance(iso, tuple):
        iso = iso[0] if iso else None
    if iso:
        parts.append(f"ISO {iso}")
    mm = exif.get(0xA405) or exif.get(0x920A)     # 35mm equivalent, else actual
    if mm and float(mm) > 0:
        parts.append(f"{round(float(mm))}mm")
    return " · ".join(parts)


def load_captions(folder: Path) -> dict[str, str]:
    """<folder>/captions.json as {lowercased file name: title}; {} if absent."""
    path = folder / "captions.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"  [captions] {path}: {e}")
        return {}
    return {name.lower(): title.strip() for name, title in data.items()
            if isinstance(title, str) and title.strip()}


def is_heavy(src: Path) -> bool:
    """True if the lightbox should get a .lg.jpg instead of the original."""
    return (src.suffix.lower() not in HEIC_EXTS
            and src.stem.lower() not in COVER_STEMS
            and src.stat().st_size > HEAVY_BYTES)


def thumb_names(src: Path) -> set[str]:
    """Every file process_image() may write under thumbs/ for `src`."""
    stem_lower = src.stem.lower()
    names = {f"{stem_lower}.jpg"}
    if src.suffix.lower() in HEIC_EXTS:
        names.add(f"{stem_lower}.full.jpg")
    if stem_lower not in COVER_STEMS:
        names.add(f"{stem_lower}.md.jpg")
    if is_heavy(src):
        names.add(f"{stem_lower}.lg.jpg")
    return names


def process_image(src: Path, thumb_dir: Path, is_cover: bool
                  ) -> tuple[int, dict] | None:
    """Produce thumb (and, for HEIC, a display-JPEG); return (wrote_n, entry).

    entry is the manifest record: {"thumb", "full", "w", "h", "shape",
    "full_w"} plus {"md", "md_w"} for non-cover frames. Paths are relative
    to the chapter folder; w/h are the thumb's display pixels (post
    EXIF-rotate); *_w are widths for srcset; shape is one of
    wide|portrait|square. Returns None to skip (unreadable HEIC with no
    pillow-heif installed, or errors).
    """
    ext = src.suffix.lower()
    stem_lower = src.stem.lower()
    max_edge = HERO_MAX if is_cover else THUMB_MAX
    thumb = thumb_dir / f"{stem_lower}.jpg"
    # Covers are only used as CSS backgrounds, so they skip the srcset sizes.
    extras = [] if is_cover else [(thumb_dir / f"{stem_lower}.md.jpg", MEDIUM_MAX)]
    large = thumb_dir / f"{stem_lower}.lg.jpg"
    if is_heavy(src):
        extras.append((large, LARGE_MAX))

    wrote = 0
    try:
        if ext in HEIC_EXTS:
            if not HEIC_OK:
                print(f"  [skip HEIC — install `pip install pillow-heif`] {src.name}")
                return None
            # HEIC needs a display copy too, since browsers can't render it.
            display = thumb_dir / f"{stem_lower}.full.jpg"
            if newer(src, thumb) or newer(src, display):
                with Image.open(src) as im:
                    save_jpeg(im.copy(), thumb, max_edge)
                    # For the "full" copy, don't downscale — clamp only if
                    # the original is truly huge (> 4000px).
                    save_jpeg(im.copy(), display, 4000)
                wrote = 1
                print(f"  {src.name:>28}  ->  thumbs/{thumb.name} + {display.name}")
            full_rel = f"thumbs/{display.name}"
        else:
            if newer(src, thumb):
                with Image.open(src) as im:
                    save_jpeg(im, thumb, max_edge)
                wrote = 1
                print(f"  {src.name:>28}  ->  thumbs/{thumb.name}")
            full_rel = src.name    # browser can show jpg/png natively

        stale = [(dst, edge) for dst, edge in extras if newer(src, dst)]
        if stale:
            with Image.open(src) as im:
                for dst, edge in stale:
                    save_jpeg(im, dst, edge)
            wrote = 1
            print(f"  {src.name:>28}  ->  "
                  + " + ".join(f"thumbs/{dst.name}" for dst, _ in stale))
        if is_heavy(src):
            full_rel = f"thumbs/{large.name}"
    except Exception as e:
        print(f"  [error {e.__class__.__name__}] {src.name}: {e}")
        return None

    # Read dims from the thumb (cheap, already EXIF-rotated). Fall back to
    # the original if the thumb is missing for some reason.
    dims = read_dims(thumb) or read_dims(src) or (0, 0)
    w, h = dims

    entry = {
        "thumb": f"thumbs/{thumb.name}",
        "full":  full_rel,
        "w":     w,
        "h":     h,
        "shape": orientation_of(w, h),
        "full_w": header_width(src.parent / full_rel),
    }
    if not is_cover:
        entry["md"] = f"thumbs/{stem_lower}.md.jpg"
        entry["md_w"] = header_width(thumb_dir / f"{stem_lower}.md.jpg")
        shot = shot_info(src)
        if shot:
            entry["shot"] = shot
    return wrote, entry


def prune_stale_thumbs(thumb_dir: Path, srcs: list[Path]) -> int:
    """Delete thumbs/*.jpg whose source photo no longer exists; return count.

    The keep-set is built from every source file (not just the ones that
    processed OK), so a HEIC skipped for lack of pillow-heif keeps its thumb.
    Names compare lowercased to match how thumbs are written.
    """
    if not thumb_dir.is_dir():
        return 0
    keep = set()
    for src in srcs:
        keep |= thumb_names(src)
    removed = 0
    for thumb in sorted(thumb_dir.iterdir()):
        if (thumb.is_file() and thumb.suffix.lower() == ".jpg"
                and thumb.name.lower() not in keep):
            thumb.unlink()
            removed += 1
            print(f"  [stale] removed thumbs/{thumb.name}")
    return removed


def natural_key(path: Path) -> list:
    """Sort key that treats digit runs as integers, so 2.jpg < 10.jpg.

    Each token becomes (0, int) or (1, str) so mixed types compare safely
    and numbers always order before letters at the same position.
    """
    name = path.name.lower()
    return [(0, int(t)) if t.isdigit() else (1, t)
            for t in re.split(r"(\d+)", name) if t]


def process_folder(folder: Path, label: str) -> tuple[int, int, dict | None]:
    """Thumb every image in `folder` (non-recursive) and write manifest.json.

    Returns (wrote_count, skipped_count, manifest_dict_or_None).
    """
    thumb_dir = folder / "thumbs"
    made = skipped = 0
    frames: list[dict] = []   # non-cover entries, in filename sort order
    cover_entry: dict | None = None

    # Case-insensitive dedupe + natural sort. Skip the thumbs/ subfolder itself.
    srcs = sorted({p for p in folder.iterdir()
                   if p.is_file() and p.suffix.lower() in ALL_EXTS},
                  key=natural_key)
    captions = load_captions(folder)
    for name in sorted(set(captions) - {s.name.lower() for s in srcs}):
        print(f"  [captions] {label}: no photo named {name}")
    for src in srcs:
        is_cover = src.stem.lower() in COVER_STEMS
        result = process_image(src, thumb_dir, is_cover)
        if result is None:
            skipped += 1
            continue
        wrote, entry = result
        if wrote:
            made += 1
        else:
            skipped += 1
        if is_cover:
            if src.stem.lower() == "cover":   # cover-portrait is referenced from the HTML only
                cover_entry = entry
        else:
            title = captions.get(src.name.lower())
            if title:
                entry["title"] = title
            frames.append(entry)

    prune_stale_thumbs(thumb_dir, srcs)

    # Only chapter folders (those with actual frames) get a manifest.
    # The series root — Norway/, Iceland/, austria/, shanghai/ — usually holds only cover.jpg;
    # writing a manifest there would be misleading.
    manifest = None
    if frames:
        manifest = {
            "cover":  cover_entry,   # entry dict or null
            "frames": frames,
        }
        (folder / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8")

    return made, skipped, manifest


def process_tree(root_name: str) -> tuple[int, int, dict[str, dict]]:
    """Thumb the whole tree; return totals + {slug: manifest} for chapters."""
    src_dir = ROOT / root_name
    if not src_dir.is_dir():
        print(f"[skip] {root_name} — no such directory")
        return 0, 0, {}

    total_wrote = total_skip = 0
    chapter_manifests: dict[str, dict] = {}

    # Root folder itself (series cover.*; ignore any loose frames here).
    w, s, _ = process_folder(src_dir, root_name)
    total_wrote += w
    total_skip  += s

    # Each subfolder = one chapter. Ignore `thumbs/`.
    for sub in sorted(p for p in src_dir.iterdir() if p.is_dir()):
        if sub.name == "thumbs":
            continue
        w, s, m = process_folder(sub, f"{root_name}/{sub.name}")
        total_wrote += w
        total_skip  += s
        if m is not None:
            chapter_manifests[sub.name] = m

    print(f"[{root_name}] wrote {total_wrote}, up-to-date {total_skip}")
    return total_wrote, total_skip, chapter_manifests


def inject_into_html(html_path: Path, var_name: str, data: dict) -> None:
    """Rewrite the block between MANIFEST_BEGIN/END markers in `html_path`."""
    if not html_path.is_file():
        print(f"[inline] {html_path.name}: not found, skipping")
        return
    text = html_path.read_text(encoding="utf-8")
    payload = (
        f"      // MANIFEST_BEGIN — generated by make_thumbs.py, do not edit\n"
        f"      window.{var_name} = {json.dumps(data, indent=8, ensure_ascii=False)};\n"
        f"      // MANIFEST_END"
    )
    pattern = re.compile(
        r"      // MANIFEST_BEGIN.*?// MANIFEST_END",
        re.DOTALL,
    )
    if not pattern.search(text):
        print(f"[inline] {html_path.name}: no MANIFEST markers found — skipped")
        return
    # A function, so backslashes in the JSON (escaped quotes in a caption)
    # are not read as regex escapes.
    new_text = pattern.sub(lambda _: payload, text)
    if new_text != text:
        html_path.write_text(new_text, encoding="utf-8")
        print(f"[inline] {html_path.name}: refreshed {var_name} "
              f"({len(data)} chapters)")
    else:
        print(f"[inline] {html_path.name}: already up to date")


if __name__ == "__main__":
    if not HEIC_OK:
        print("[note] HEIC support disabled — `pip install pillow-heif` to enable.\n")

    per_tree: dict[str, dict[str, dict]] = {}
    for d in SOURCE_DIRS:
        _, _, chapters = process_tree(d)
        per_tree[d] = chapters

    for html_name, (folder, var_name) in INLINE_TARGETS.items():
        inject_into_html(ROOT / html_name, var_name, per_tree.get(folder, {}))

    print("\nDone. Grid reads window.<VAR> injected into the HTML "
          "— no fetch, no server required.")
