import os
import random
import sys

import pytest
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import quick_ocr as q  # noqa: E402

W, H = 12, 8


def column_image(white_rows, x=5):
    img = Image.new("RGB", (W, H), q.BLACK)
    px = img.load()
    for y in white_rows:
        px[x, y] = q.WHITE
    return img


def column(img, x=5):
    return [img.getpixel((x, y)) for y in range(H)]


def test_two_pixel_run_at_bottom_edge_does_not_crash():
    img = q.remove_vertical_white_pixels(column_image([H - 2, H - 1]))
    assert column(img) == [q.BLACK] * H


def test_two_pixel_run_at_top_edge_does_not_wrap_around():
    img = q.remove_vertical_white_pixels(column_image([0, 1, H - 4, H - 3, H - 2]))
    # the 3-px run near the bottom must survive; old code wiped it via negative indexes
    assert column(img)[H - 4:H - 1] == [q.WHITE] * 3
    assert column(img)[:2] == [q.BLACK] * 2


def test_horizontal_edges():
    img = Image.new("RGB", (W, H), q.BLACK)
    px = img.load()
    px[W - 2, 3] = px[W - 1, 3] = q.WHITE      # right edge
    px[0, 5] = px[1, 5] = q.WHITE              # left edge
    for x in range(W - 4, W - 1):
        px[x, 5] = q.WHITE                     # 3-px stroke on same row
    q.remove_horizontal_white_pixels(img)
    assert img.getpixel((W - 1, 3)) == q.BLACK
    assert [img.getpixel((x, 5)) for x in range(W - 4, W - 1)] == [q.WHITE] * 3


def test_long_runs_are_kept_short_runs_removed():
    img = column_image([1, 2, 3, 4])
    assert column(q.remove_vertical_white_pixels(img))[1:5] == [q.WHITE] * 4
    img = column_image([3, 4])
    assert column(q.remove_vertical_white_pixels(img)) == [q.BLACK] * H


def test_find_tesseract_env_override(tmp_path, monkeypatch):
    fake = tmp_path / "tesseract"
    fake.write_text("")
    monkeypatch.setenv("TESSERACT_CMD", str(fake))
    assert q.find_tesseract() == str(fake)
    monkeypatch.setenv("TESSERACT_CMD", str(tmp_path / "missing"))
    assert q.find_tesseract() is None


def test_unique_path(tmp_path):
    (tmp_path / "ABC.png").write_bytes(b"")
    (tmp_path / "ABC_1.png").write_bytes(b"")
    assert q.unique_path(str(tmp_path), "ABC") == str(tmp_path / "ABC_2.png")


def _font():
    for path in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, 34)
    pytest.skip("no TrueType font available for synthetic captchas")


@pytest.mark.skipif(q.find_tesseract() is None, reason="tesseract not installed")
def test_end_to_end_on_synthetic_captchas(tmp_path):
    q.pytesseract.pytesseract.tesseract_cmd = q.find_tesseract()
    src, out = tmp_path / "saved_captcha", tmp_path / "processed_captcha"
    src.mkdir()
    font, rnd = _font(), random.Random(1)
    truth = {}
    for k in range(8):
        text = "".join(rnd.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(6))
        img = Image.new("RGBA", (200, 60), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.text((12, 10), text, font=font, fill=(30, 30, 30, 255))
        d.line([(0, 0), (199, 0)], fill=(30, 30, 30, 255), width=2)      # edge noise
        d.line([(0, 59), (199, 58)], fill=(30, 30, 30, 255), width=2)
        name = f"{k}.png"
        img.save(src / name)
        truth[name] = text

    results = q.process_all_captchas(str(src), str(out))

    assert len(results) == len(truth)                 # no image crashes or is skipped
    correct = sum(results[n] == t for n, t in truth.items())
    assert correct >= 6, (results, truth)
    assert len(os.listdir(out)) == len(results)
