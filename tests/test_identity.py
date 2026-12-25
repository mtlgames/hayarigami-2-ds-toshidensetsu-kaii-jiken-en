"""Identity build: unpack then repack with no edits gives the dump back. Skips when rom/ is absent."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import ndspy.codeCompression
import ndspy.lz10

import build
import lz10

pytestmark = pytest.mark.skipif(not build.ROM.exists(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def image():
    return build.Image(build.ROM.read_bytes())


def test_no_edit_build_is_the_dump(image):
    assert image.pack() == image.orig


def test_compressor_roundtrip():
    for raw in (b"", b"a", b"abcabcabcabc", bytes(5000), bytes(range(256)) * 40):
        assert ndspy.lz10.decompress(lz10.compress(raw)) == raw


def test_edited_file_reaches_the_image(image):
    path = "dat/Selecter.dat"
    old = image.files[path]
    image.files[path] = old + b"\x00" * 0x40  # longer: the whole image is laid out again
    try:
        new = build.Image(image.pack())
    finally:
        image.files[path] = old
    assert new.files[path] == old + b"\x00" * 0x40
    assert {p for p, data in new.files.items() if data != image.files[p]} == {path}
    assert new.arm9 == image.arm9


@pytest.mark.slow
def test_recompressed_build(image):
    """Every LZ10 blob comes out byte for byte; arm9 (BLZ) differs in one footer byte and unpacks the same."""
    assert len(image.packed) > 1000
    data = image.pack(recompress=True)
    new = build.Image(data)
    assert [p for p in image.packed if new.rom.files[new.ids[p]] != image.rom.files[image.ids[p]]] == []
    assert new.arm9 == image.arm9
    a, b = image.rom.arm9, new.rom.arm9
    assert len(a) == len(b) and [i for i in range(len(a)) if a[i] != b[i]] == [len(a) - 8]
    assert struct.unpack_from("<I", b, build.STATIC_END)[0] == 0x02000000 + len(b)
    # outside arm9 and the header CRC's solved bytes the image is the dump's
    start = struct.unpack_from("<I", image.orig, 0x20)[0]
    diff = [i for i in range(0, len(data), 0x1000) if data[i:i + 0x1000] != image.orig[i:i + 0x1000]]
    assert set(diff) <= {0, (start + len(a) - 8) // 0x1000 * 0x1000}


def test_grown_arm9_moves_the_end_pointer(image):
    out = build.pack_arm9(image.arm9 + bytes(range(256)) * 4)
    raw, end = ndspy.codeCompression.decompress(out), build.STATIC_END
    assert raw[:end] == image.arm9[:end] and raw[end + 4:len(image.arm9)] == image.arm9[end + 4:]
    assert struct.unpack_from("<I", out, end)[0] == 0x02000000 + len(out)
