#!/usr/bin/env python3
"""Full ARM listing of the unpacked arm9 -> work/re/arm9.s, with literal values, call targets and a caller index.

    python -X utf8 tools/debug/listing.py              # write the listing
    python -X utf8 tools/debug/listing.py f 2017854    # print the function holding an address
    python -X utf8 tools/debug/listing.py x 2017854    # callers (bl/b) and literal-pool words equal to an address

Functions are split at `push`/`stmdb sp!` prologues and at every bl target."""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARM9 = ROOT / "work" / "unpack" / "arm9d.bin"
OUT = ROOT / "work" / "re" / "arm9.s"
BASE = 0x02000000
CODE_END = 0x62000


def write():
    import capstone
    data = ARM9.read_bytes()
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    md.skipdata = True
    lines, targets = [], set()
    for ins in md.disasm(data[:CODE_END], BASE):
        word = struct.unpack_from("<I", data, ins.address - BASE)[0] if ins.size == 4 else 0
        text = f"{ins.mnemonic} {ins.op_str}"
        m = re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", text) or (re.search(r"\[pc\]", text) and "0")
        if m:
            at = ins.address + 8 + (int(m[1], 0) if m != "0" else 0) - BASE
            if 0 <= at < len(data) - 3:
                text += f"  ; ={struct.unpack_from('<I', data, at)[0]:#010x}"
        if ins.mnemonic in ("bl", "blx") and ins.op_str.startswith("#"):
            targets.add(int(ins.op_str[1:], 16))
        lines.append((ins.address, word, text))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for addr, word, text in lines:
            if addr in targets:
                f.write(f"\n== {addr:08x}\n")
            f.write(f"{addr:08x} {word:08x} {text}\n")
    print(OUT, len(lines), "instructions,", len(targets), "functions")


def function(addr):
    block = []
    for chunk in OUT.read_text(encoding="utf-8").split("\n== ")[1:]:
        start = int(chunk[:8], 16)
        if start > addr:
            break
        block = chunk
    print("== " + block)


def xref(addr):
    want = f"{addr:08x}"
    current = "?"
    for line in OUT.read_text(encoding="utf-8").splitlines():
        if line.startswith("== "):
            current = line[3:]
        elif re.search(rf"\bb\w* #0x{addr:x}\b", line) or line[9:17] == want or f"=0x{want}" in line:
            print(f"in {current}: {line}")
    data = ARM9.read_bytes()
    for i in range(CODE_END, len(data) - 3, 4):
        if struct.unpack_from("<I", data, i)[0] == addr:
            print(f"data word at {BASE + i:08x}")


def compact(lo, hi):
    """A short form of a range -> work/re/o.txt: no opcode words, no literal pools, 5-digit addresses."""
    out, keep = [], True
    listing = OUT.read_text(encoding="utf-8")
    jumps = {int(t, 16) for t in re.findall(r" b(?!l)\w* #0x([0-9a-f]+)", listing)}
    for line in listing.splitlines():
        if line.startswith("== "):
            head, keep = int(line[3:], 16), True
            if lo <= head < hi:
                out.append(f"== {head & 0xFFFFF:05x}")
            continue
        if not line or not lo <= int(line[:8], 16) < hi:
            continue
        text = line[18:]
        if not keep and (int(line[:8], 16) in jumps or re.match(r"(push|stmdb sp!|sub sp)", text)):
            keep = True
        if keep:
            text = re.sub(r"\[pc[^\]]*\]  ; ", "", text).replace("#0x20", "@") if "bl" in text or "b" == text[0] \
                else re.sub(r"\[pc[^\]]*\]  ; ", "", text)
            out.append(f"{int(line[:8], 16) & 0xFFFFF:05x} {text}")
        if re.match(r"(pop \{.*pc\}|bx lr|bx ip|ldm sp!, \{.*pc\})$", text):
            keep = False  # what follows is a literal pool until the next function or branch target
            out.append("--")
    (OUT.parent / "o.txt").write_text("\n".join(out), encoding="utf-8")
    print(len(out), "lines")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        write()
    elif sys.argv[1] == "d":
        compact(int(sys.argv[2], 16), int(sys.argv[3], 16))
    else:
        for a in sys.argv[2:]:
            {"f": function, "x": xref}[sys.argv[1]](int(a, 16))
