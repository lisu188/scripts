import pytest

pytest.importorskip("PIL")

from PIL import Image

from frame import merge


def test_merge_alpha_composites_watermark(tmp_path):
    image_path = tmp_path / "image.png"
    watermark_path = tmp_path / "watermark.png"

    Image.new("RGBA", (2, 2), (0, 0, 0, 255)).save(image_path)
    Image.new("RGBA", (1, 1), (255, 0, 0, 128)).save(watermark_path)

    result = merge(image_path, watermark_path)

    assert result.size == (2, 2)
    assert result.getpixel((0, 0)) == (128, 0, 0, 255)
