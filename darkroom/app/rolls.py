"""Reading an M-Film card: the roll logs the camera writes beside the pictures
(DCIM/xxxCANON/ROLL_nnn.TXT) and the previews inside the CR2 files.

A log, as M-Film's filmroll.c writes it:

    # ML film mode roll log (filmroll module)
    roll = 013
    film = portra400
    exposures = 21
    format = xpan                 (X-Pan rolls only)
    loaded = 2026-11-25 10:00:00

    1  IMG_0701.CR2  2026-11-25 10:02:11  f/8
    ...
    # rewound 2026-11-25 11:00:00 after 5 of 21 frames

A roll that runs past IMG_9999 goes on in the next DCIM folder with a log of
the same number there; both are read as one roll.
"""

import os
import re
import struct

LOG_NAME = re.compile(r"^ROLL_(\d{3})\.TXT$", re.IGNORECASE)


def find_dcim(root):
    """The card's DCIM folder: root itself, root/DCIM, or the DCIM above a picture folder in it
    (E:\\DCIM\\100MSDCF chosen by hand)."""
    root = os.path.normpath(root)
    if os.path.basename(root).upper() == "DCIM":
        return root
    parent = os.path.dirname(root)
    if os.path.basename(parent).upper() == "DCIM" and parent != root:
        return parent
    d = os.path.join(root, "DCIM")
    return d if os.path.isdir(d) else None


def _frame_file(folder, name):
    """The frame's file on the card: as logged, Canon's _MG_ name (Adobe RGB), or a JPEG."""
    p = os.path.join(folder, name)
    if os.path.isfile(p):
        return p, "raw"
    if name.upper().startswith("IMG_"):
        alt = os.path.join(folder, "_MG_" + name[4:])
        if os.path.isfile(alt):
            return alt, "raw"
    stem = os.path.splitext(p)[0]
    for ext in (".JPG", ".jpg"):
        if os.path.isfile(stem + ext):
            return stem + ext, "jpeg"
    return p, "missing"


def read_log(path, roll):
    folder = os.path.dirname(path)
    with open(path, "r", encoding="latin-1") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                m = re.search(r"rewound .* after (\d+) of (\d+) frames", line)
                if m:
                    roll["rewound"] = True
                continue
            if "=" in line and not line[0].isdigit():
                k, v = (s.strip() for s in line.split("=", 1))
                if k == "film" and not roll.get("film"):
                    roll["film"] = v
                elif k == "exposures":
                    roll["exposures"] = int(v) if v.isdigit() else roll.get("exposures", 36)
                elif k == "format":
                    roll["format"] = "xpan" if v.lower() == "xpan" else "135"
                elif k == "loaded" and (not roll.get("loaded") or v < roll["loaded"]):
                    roll["loaded"] = v[:16]
                continue
            tok = line.split()
            if len(tok) >= 2 and tok[0].isdigit():
                no = int(tok[0])
                when = " ".join(tok[2:4])[:16] if len(tok) >= 4 else ""
                fstop = tok[4][2:] if len(tok) >= 5 and tok[4].startswith("f/") else ""
                file, kind = _frame_file(folder, tok[1])
                roll["frames"][no] = {"no": no, "name": tok[1], "path": file, "kind": kind,
                                      "when": when, "fstop": fstop}


def scan(root):
    """Every roll on the card, oldest number first."""
    dcim = find_dcim(root)
    if not dcim:
        return []
    rolls = {}
    for sub in sorted(os.listdir(dcim)):
        folder = os.path.join(dcim, sub)
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            m = LOG_NAME.match(name)
            if not m:
                continue
            n = int(m.group(1))
            roll = rolls.setdefault(n, {"number": n, "film": "", "exposures": 36, "format": "135",
                                        "loaded": "", "rewound": False, "frames": {}, "logs": []})
            roll["logs"].append(os.path.join(folder, name))
            read_log(os.path.join(folder, name), roll)
    out = []
    for n in sorted(rolls):
        r = rolls[n]
        frames = [r["frames"][k] for k in sorted(r["frames"])]
        r["frames"] = frames
        r["shot"] = len(frames)
        r["raws"] = sum(1 for f in frames if f["kind"] == "raw")
        out.append(r)
    return out


# ---------------------------------------------------------------- the CR2's own preview

def _ifd(b, off, le):
    """The tags of the TIFF directory at off: {tag: (type, count, value or offset)}, and the next one's offset."""
    e = "<" if le else ">"
    n = struct.unpack_from(e + "H", b, off)[0]
    tags = {}
    for i in range(n):
        tag, typ, cnt, val = struct.unpack_from(e + "HHII", b, off + 2 + 12 * i)
        if typ == 3 and cnt == 1:
            val = struct.unpack_from(e + "H", b, off + 2 + 12 * i + 8)[0]
        tags[tag] = (typ, cnt, val)
    nxt = struct.unpack_from(e + "I", b, off + 2 + 12 * n)[0]
    return tags, nxt


def cr2_preview(path):
    """(JPEG bytes of the big preview Canon puts in a CR2, its orientation 1/3/6/8), or (None, 1)."""
    with open(path, "rb") as f:
        head = f.read(65536)
        le = head[:2] == b"II"
        if head[:2] not in (b"II", b"MM"):
            return None, 1
        e = "<" if le else ">"
        off0 = struct.unpack_from(e + "I", head, 4)[0]
        if off0 + 2 + 12 * 64 > len(head):
            return None, 1
        tags, _ = _ifd(head, off0, le)
        orient = tags.get(0x0112, (0, 0, 1))[2]
        if 0x0111 not in tags or 0x0117 not in tags:
            return None, orient
        start, length = tags[0x0111][2], tags[0x0117][2]
        if length <= 0 or length > 40_000_000:
            return None, orient
        f.seek(start)
        return f.read(length), orient
