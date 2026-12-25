"""Slow half of the identity build: every packed blob recompressed. Its own file so tools/check.py runs it in parallel."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build

pytestmark = pytest.mark.skipif(not build.ROM.exists(), reason="no dump in rom/")


@pytest.mark.slow
def test_recompressed_build():
    """Every LZ10 blob comes out byte for byte; arm9 (BLZ) differs in one footer byte and unpacks the same."""
    image = build.Image(build.ROM.read_bytes())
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
