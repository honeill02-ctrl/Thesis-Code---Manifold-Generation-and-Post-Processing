"""ImageResizeRecolour.py

Crop, resize, and recolour manifold images.

Pipeline:
1. Resize source to 231x120.
2. Split x-axis into left/middle/right using ratios 18.5/77, 40/77, 18.5/77.
3. Remove most of the middle section, keeping only 1.5/40 at each edge.
4. Concatenate left + middle-left + middle-right + right.
5. Resize combined image to 120x120.
6. Recolour with seed-based flood fill:
   - Green: object interior
   - Red: background
   - Blue: border lines and dark pixels
"""

from __future__ import annotations

import os
from collections import deque
from pathlib import Path
from typing import Iterable

try:
    from PIL import Image
except ImportError as exc:
    raise SystemExit("Pillow is required. Install with: pip install pillow") from exc

try:
    import numpy as np
except ImportError as exc:
    raise SystemExit("NumPy is required. Install with: pip install numpy") from exc

# Paths
INPUT_DIR = Path(
    r"C:\Users\honei\OneDrive\Documents\0. Final Year Subjects\Thesis Work\0. Harry's Work\5. Harry Training Data Generation\Generated Manifold Data\RGB images"
)
OUTPUT_DIR = Path(
    r"C:\Users\honei\OneDrive\Documents\0. Final Year Subjects\Thesis Work\0. Harry's Work\5. Harry Training Data Generation\Generated Manifold Data\RGB images coloured"
)

# Sizes
INPUT_SIZE = (231, 120)    # (width, height) before crop/combine
OUTPUT_SIZE = (120, 120)   # (width, height) final output
FORCE_INPUT_SIZE = True    # Resize any non-231x120 input before processing

# Recolouring thresholds
# Pixels darker than BORDER_LUMA_MAX are treated as borders and stop flood fill.
BORDER_LUMA_MAX = 80
# Pixels brighter than this are eligible as flood-fill starting points.
FILL_LUMA_MIN = 40

# Target colours (RGB)
RED = np.array([255, 0, 0], dtype=np.float32)
GREEN = np.array([0, 255, 0], dtype=np.float32)
BLUE = np.array([0, 0, 255], dtype=np.float32)

# Seed points in 120x120 output space
GREEN_SEEDS = [(3, 57), (60, 60), (117, 57)]
RED_SEEDS = [(3, 3), (116, 3), (3, 116), (116, 116)]

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


def compute_sections(width: int) -> tuple[int, int, int]:
    """Return (left_w, middle_w, right_w) that sum exactly to width."""
    left = round(width * 18.5 / 77)
    middle = round(width * 40.0 / 77)
    right = width - left - middle
    return left, middle, right


def crop_and_combine(im: Image.Image) -> Image.Image:
    """Resize to INPUT_SIZE then strip the center of the middle section."""
    if FORCE_INPUT_SIZE and im.size != INPUT_SIZE:
        im = im.resize(INPUT_SIZE, Image.BICUBIC)

    w, h = im.size
    left_w, middle_w, right_w = compute_sections(w)
    x1 = left_w
    x2 = left_w + middle_w

    left = im.crop((0, 0, x1, h))
    middle = im.crop((x1, 0, x2, h))
    right = im.crop((x2, 0, w, h))

    keep_each = max(1, round(middle_w * 1.5 / 40))
    middle_left = middle.crop((0, 0, keep_each, h))
    middle_right = middle.crop((middle_w - keep_each, 0, middle_w, h))

    new_w = left_w + keep_each * 2 + right_w
    combined = Image.new("RGB", (new_w, h))
    x = 0
    combined.paste(left, (x, 0))
    x += left_w
    combined.paste(middle_left, (x, 0))
    x += keep_each
    combined.paste(middle_right, (x, 0))
    x += keep_each
    combined.paste(right, (x, 0))
    return combined


def perceived_luma(pixel: np.ndarray) -> float:
    """Perceived luminance (0-255) of an RGB pixel."""
    return 0.299 * pixel[0] + 0.587 * pixel[1] + 0.114 * pixel[2]


def flood_fill(
    img_np: np.ndarray,
    visited: np.ndarray,
    seed_x: int,
    seed_y: int,
) -> list[tuple[int, int, float]]:
    """4-connected flood fill that stops at dark border pixels."""
    h, w = img_np.shape[:2]
    if not (0 <= seed_x < w and 0 <= seed_y < h):
        return []
    if visited[seed_y, seed_x]:
        return []
    if perceived_luma(img_np[seed_y, seed_x]) < FILL_LUMA_MIN:
        return []

    filled: list[tuple[int, int, float]] = []
    queue: deque[tuple[int, int]] = deque([(seed_x, seed_y)])

    while queue:
        x, y = queue.popleft()
        if not (0 <= x < w and 0 <= y < h):
            continue
        if visited[y, x]:
            continue

        luma = perceived_luma(img_np[y, x])
        if luma < BORDER_LUMA_MAX:
            continue

        visited[y, x] = True
        filled.append((x, y, luma))
        queue.append((x + 1, y))
        queue.append((x - 1, y))
        queue.append((x, y + 1))
        queue.append((x, y - 1))

    return filled


def apply_gradient_fill(
    out: np.ndarray,
    filled: list[tuple[int, int, float]],
    target_colour: np.ndarray,
) -> None:
    """Blend target colour toward blue for darker anti-aliased edge pixels."""
    for x, y, luma in filled:
        t = (luma - BORDER_LUMA_MAX) / (255.0 - BORDER_LUMA_MAX)
        t = max(0.0, min(1.0, t))
        out[y, x] = t * target_colour + (1.0 - t) * BLUE


def recolour(img_pil: Image.Image) -> Image.Image:
    """Apply flood-fill recolouring to a 120x120 RGB image."""
    img_np = np.array(img_pil, dtype=np.float32)
    h, w = img_np.shape[:2]
    out = np.zeros_like(img_np)
    visited = np.zeros((h, w), dtype=bool)

    # 1) Green fill: object interior
    for sx, sy in GREEN_SEEDS:
        filled = flood_fill(img_np, visited, sx, sy)
        apply_gradient_fill(out, filled, GREEN)

    # 2) Red fill: background
    for sx, sy in RED_SEEDS:
        filled = flood_fill(img_np, visited, sx, sy)
        apply_gradient_fill(out, filled, RED)

    # 3) Remaining bright unvisited pixels are internal gaps; mark red blend.
    for y in range(h):
        for x in range(w):
            if visited[y, x]:
                continue
            luma = perceived_luma(img_np[y, x])
            if luma >= BORDER_LUMA_MAX:
                visited[y, x] = True
                t = (luma - BORDER_LUMA_MAX) / (255.0 - BORDER_LUMA_MAX)
                t = max(0.0, min(1.0, t))
                out[y, x] = t * RED + (1.0 - t) * BLUE

    # 4) Remaining dark pixels are borders; set pure blue.
    for y in range(h):
        for x in range(w):
            if not visited[y, x]:
                out[y, x] = BLUE

    return Image.fromarray(out.astype(np.uint8), mode="RGB")


def process_image(path: Path) -> Image.Image:
    """Read, transform, and recolour one image."""
    with Image.open(path) as im:
        im = im.convert("RGB")

    combined = crop_and_combine(im)
    resized = combined.resize(OUTPUT_SIZE, Image.BICUBIC)
    return recolour(resized)


def iter_images(folder: Path) -> Iterable[Path]:
    """Yield supported image files recursively from folder."""
    for root, _, files in os.walk(folder):
        for name in files:
            if Path(name).suffix.lower() in SUPPORTED_EXTENSIONS:
                yield Path(root) / name


def main() -> None:
    """Batch process all images from INPUT_DIR into OUTPUT_DIR."""
    if not INPUT_DIR.exists():
        raise SystemExit(f"Input directory not found: {INPUT_DIR}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    images = list(iter_images(INPUT_DIR))
    if not images:
        raise SystemExit(f"No images found in {INPUT_DIR}")

    failed = 0
    for src in images:
        rel = src.relative_to(INPUT_DIR)
        dst = OUTPUT_DIR / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            out = process_image(src)
            out.save(dst)
        except Exception as exc:
            print(f"Failed: {src} -> {exc}")
            failed += 1

    print(f"Done. Processed {len(images) - failed}/{len(images)} image(s) to {OUTPUT_DIR}")
    if failed:
        print(f"  {failed} image(s) failed - see errors above.")


if __name__ == "__main__":
    main()
