# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow>=11"]
# ///
"""Crop photos to 16:9 and shrink them before they go into the example content.

Every picture in the example content is a 16:9 JPEG, 1280x720 at quality 70,
so the repository stays small and teasers, lead images and updates share one
shape::

    uv run --script scripts/prepare_photos.py --out resized IMG_1.jpg IMG_2.jpg

Each output keeps the input's file name stem, lowercased, with a ``.jpg``
suffix. Append ``@<y>`` to a path to move the crop window of a tall photo:
``0`` keeps the top, ``1`` the bottom, and the default ``0.4`` sits a little
above the middle, where faces usually are. The photo's EXIF orientation is
applied first, and its metadata (camera, location) is not copied.
"""

from pathlib import Path
from PIL import Image
from PIL import ImageOps

import argparse
import sys


WIDTH, HEIGHT = 1280, 720
QUALITY = 70
DEFAULT_Y = 0.4


def prepare(source: Path, target: Path, y: float = DEFAULT_Y) -> tuple[int, int]:
    """Write a 16:9, 1280x720 JPEG of ``source`` to ``target``.

    :param source: The original photo.
    :param target: Where to write the result.
    :param y: Vertical position of the crop window, from 0 (top) to 1 (bottom).
    :returns: The size of the written image.
    """
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
    image = ImageOps.fit(
        image, (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS, centering=(0.5, y)
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    return image.size


def parse_source(value: str) -> tuple[Path, float]:
    """Split ``photo.jpg@0.3`` into the path and the crop position.

    :param value: A path, optionally followed by ``@<y>``.
    :returns: The path and the vertical crop position.
    """
    path, _, y = value.rpartition("@") if "@" in value else (value, "", "")
    return Path(path), float(y) if y else DEFAULT_Y


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="output folder")
    parser.add_argument("photos", nargs="+", help="photos, each optionally @<y>")
    args = parser.parse_args(argv)
    for value in args.photos:
        source, y = parse_source(value)
        target = args.out / f"{source.stem.lower()}.jpg"
        width, height = prepare(source, target, y)
        print(f"{target} {width}x{height} {target.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
