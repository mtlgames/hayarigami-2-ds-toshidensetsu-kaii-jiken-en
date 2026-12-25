#!/usr/bin/env python3
"""arm9 engine work: the extra autoload block (code of asm/*.s, then relocated strings) and the patches that use it.

    code = Arm9(decompressed arm9)
    code.string(0x0206xxxx, b"text")   put a NUL-ended string in the block and point every pointer to the old one at it
    code.finish()                      the decompressed arm9 with the block appended

The block is a third autoload entry: crt0 copies it to BASE (the end of .bss) at boot and the main arena starts
after it, so nothing else can own that RAM. Notes: docs/re/text-engine.md."""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASM = ["vwf.s"]
RAM = 0x02000000
BASE = 0x02110920  # end of .bss in the dump = its main arena start
PARAMS = 0xBA0  # module params: autoload list start, end, autoload data start, .bss start, .bss end
LIST = 0x6F7A0  # the dump's autoload list, at the end of the image
ARENA_LO = 0x528B8  # literal in OS_GetInitArenaLo
NOP = 0xE1A00000

# address: (the dump's word, what replaces it: a word, or ("bl"|"b", label))
PATCHES = {
    # message characters advance by their own width
    0x0201888C: (0xEB00152E, ("bl", "char_width")),
    # menu strings: width, then drawing
    0x02022B08: (0xE92D41F0, ("b", "string_width")),
    0x020223B8: (0xE92D4FF0, ("b", "draw_string")),
    # the text canvas's letter spacing, -1 px in the dump (a record only ever held one glyph) -> 0
    0x020219B0: (0xE243100D, 0xE243100C),
    # encyclopedia body, drawn unit by unit
    0x02036834: (0xE7D82001, ("bl", "body_trail")),
    0x0203694C: (0xEBFF9CFE, ("bl", "body_width")),
    # message preview: single bytes stay single bytes (were padded to two)
    0x02017D28: (0xE2844002, 0xE2844001),
    0x02017D90: (0xE2844002, 0xE2844001),
    0x02017E04: (0xE2844002, 0xE2844001),
    0x02017E6C: (0xE2844002, 0xE2844001),
    0x02017F10: (0xE3A08020, 0xE3A08000),
    0x02017F14: (0xE7C75004, ("bl", "preview_put")),
    0x02017F18: (0xE2840001, NOP),
    0x02017F1C: (0xE2844002, NOP),
    0x02017F20: (0xE7C78000, NOP),
    # strings centred or sized by byte length: database pop-up, sound room list (2) and monitor (2), side-story subject
    0x02017770: (0xEB011606, ("bl", "six_pixels")),
    0x0203C864: (0xEB0081C9, ("bl", "six_pixels")),
    0x0203C8C0: (0xEB0081B2, ("bl", "six_pixels")),
    0x0203CDB4: (0xEB008075, ("bl", "six_pixels")),
    0x0203CE04: (0xEB008061, ("bl", "six_pixels")),
    0x0203E6C8: (0xEB007A30, ("bl", "six_pixels")),
    0x0203E6CC: (0xE3A0100D, 0xE3A0100C),  # was 6.5 px a byte
    # given name before surname: save slot, side-story subject, name confirmation
    0x02030818: (0xE1A02008, 0xE2882020),  # add r2, r8, #0x20
    0x0203081C: (0xE2883020, 0xE1A03008),  # mov r3, r8
    0x0203E6A4: (0xE28D2064, 0xE28D2044),
    0x0203E6A8: (0xE28D3044, 0xE28D3064),
    0x02031904: (0xE3A00000, 0xE3A00001),
    0x02031924: (0xE3A00001, 0xE3A00000),
    # name entry: 8 cells of 11 px (were 5 of 18), whatever length the caller asks for
    0x0202EE2C: (0xE3500000, 0xE3A00008),  # mov r0, #8
    0x0202EE34: (0xDA000001, 0xE1C100B6),  # strh r0, [r1, #6]
    0x0202EE38: (0xE3500010, 0xE3A00001),  # mov r0, #1
    0x0202EE3C: (0xBA000003, 0xE12FFF1E),  # bx lr
    0x0202BBB8: (0xE0910140, 0xE09100C0),  # touched cell = x / 11: asr #1 and its multiplier
    0x0202C1FC: (0x38E38E39, 0x2E8BA2E9),
    0x0202D1E8: (0xE3A0901D, 0xE3A09019),  # cursor under a letter instead of a kanji
    0x0202D2B8: (0xE2899012, 0xE289900B),
    0x0202D2BC: (0xE28AA012, 0xE28AA00B),
    0x0202DC18: (0xE28AA012, 0xE28AA00B),
    # name entry opens on the letters page
    0x0202B7A0: (0xE5C40002, 0xE3A01002),  # mov r1, #2
    0x0202B7C4: (0xE5C40002, 0xE5C41002),  # strb r1, [r4, #2]
}


def letters():
    """The name entry's letters page: 8 rows of 10 three-byte keys, one byte a letter, capitals first."""
    empty = "\u3326".encode("cp932") + b"\0"
    rows = ["ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZ", "abcdefghij", "klmnopqrst", "uvwxyz", "1234567890", "-'."]
    return b"".join(b"".join(c.encode() + b"\0\0" for c in row) + empty * (10 - len(row)) for row in rows)


# address: (first bytes in the dump, what replaces them)
DATA = {
    0x0206C3F0: ("１".encode("cp932"), letters()),
    0x0206E248: ("＊".encode("cp932"), b"*\0"),  # an empty name cell
    0x0206E6F0: (b"\x87\x6e", b" \0"),  # between the names in their confirmation
    0x0206EE38: (b"%s%s\0", b"%s %s\0"),  # a side story's subject when it is the player
}


def assemble():
    """The hook code at BASE and its label addresses."""
    import keystone
    source = "\n".join((ROOT / "asm" / name).read_text(encoding="utf-8") for name in ASM)
    lines = [line.split("@")[0].strip() for line in source.splitlines()]
    labels = [line[:-1] for line in lines if line.endswith(":")] + \
             [line.split(":")[0] for line in lines if ": .word" in line]
    # keystone has no symbol table: read each label's address back from a .word list after the code
    lines += [f".word {label}" for label in labels]
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    blob = bytes(ks.asm("\n".join(line for line in lines if line), BASE)[0])
    size = len(blob) - 4 * len(labels)
    where = dict(zip(labels, struct.unpack_from(f"<{len(labels)}I", blob, size)))
    return blob[:size], where


def branch(kind, source, target):
    return (0xEB000000 if kind == "bl" else 0xEA000000) | ((target - source - 8) >> 2 & 0xFFFFFF)


class Arm9:
    def __init__(self, raw):
        self.raw = bytearray(raw)
        self.block, self.labels = assemble()
        self.block = bytearray(self.block)
        for address, (old, new) in PATCHES.items():
            word = struct.unpack_from("<I", self.raw, address - RAM)[0]
            if word != old:
                raise ValueError(f"{address:08x} holds {word:08x}, expected {old:08x}")
            if isinstance(new, tuple):
                new = branch(new[0], address, self.labels[new[1]])
            struct.pack_into("<I", self.raw, address - RAM, new)
        for address, (old, new) in DATA.items():
            at = address - RAM
            if self.raw[at:at + len(old)] != old:
                raise ValueError(f"{address:08x} does not hold the dump's data")
            self.raw[at:at + len(new)] = new

    def pointers(self, address):
        """Offsets of every aligned word of the dump's image that equals an address."""
        want, out, at = struct.pack("<I", address), [], -1
        while (at := self.raw.find(want, at + 1)) >= 0:
            if at % 4 == 0:
                out.append(at)
        return out

    def append(self, data):
        self.block += bytes(-len(self.block) % 4)
        address = BASE + len(self.block)
        self.block += data
        return address

    def string(self, address, data):
        slots = self.pointers(address)
        if not slots:
            raise ValueError(f"no pointer to {address:08x}: the string can only be rewritten in place")
        new = self.append(data + b"\0")
        for at in slots:
            struct.pack_into("<I", self.raw, at, new)
        return new

    def finish(self):
        block = bytes(self.block) + bytes(-len(self.block) % 32)
        start, end = struct.unpack_from("<II", self.raw, PARAMS)
        if (start, end) != (RAM + LIST, RAM + len(self.raw)):
            raise ValueError("the autoload list is not at the end of the image")
        entries = bytes(self.raw[LIST:]) + struct.pack("<3I", BASE, len(block), 0)
        out = self.raw[:LIST] + block + entries
        struct.pack_into("<II", out, PARAMS, start + len(block), start + len(block) + len(entries))
        if struct.unpack_from("<I", out, ARENA_LO)[0] != BASE:
            raise ValueError("arena start literal moved")
        struct.pack_into("<I", out, ARENA_LO, BASE + len(block))
        return bytes(out)


if __name__ == "__main__":
    code, where = assemble()
    print(len(code), "bytes")
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    names = {v: k for k, v in where.items()}
    for ins in md.disasm(code, BASE):
        if ins.address in names:
            print(f"{names[ins.address]}:")
        print(f"  {ins.address:08x} {ins.mnemonic} {ins.op_str}")
