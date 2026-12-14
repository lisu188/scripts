#!/usr/bin/env python3

import argparse
from pathlib import Path

from PIL import Image


def merge(image_path, watermark_path):
    image = Image.open(image_path).convert("RGBA")
    watermark = Image.open(watermark_path).convert("RGBA")
    resampling = getattr(Image, "Resampling", Image).LANCZOS
    watermark = watermark.resize(image.size, resampling)
    return Image.alpha_composite(image, watermark)


def main():
    parser = argparse.ArgumentParser(description="Overlay a watermark image.")
    parser.add_argument("image", type=Path)
    parser.add_argument("watermark", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()

    result = merge(args.image, args.watermark)
    if args.output:
        result.save(args.output)
    else:
        result.show()


if __name__ == "__main__":
    main()
