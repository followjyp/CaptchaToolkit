import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import collect_captcha as c  # noqa: E402


def test_next_index_continues_numbering(tmp_path):
    assert c.next_index(str(tmp_path)) == 1
    for name in ("1.png", "7.png", "12.png", "ABC.png", "3.jpg"):
        (tmp_path / name).write_bytes(b"")
    assert c.next_index(str(tmp_path)) == 13


def test_parse_args_defaults():
    a = c.parse_args([])
    assert (a.count, a.batch, a.pause, a.port) == (200, 10, 30, 9222)
