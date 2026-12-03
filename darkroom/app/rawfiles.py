"""RAW files from any camera LibRaw reads (Sony ARW, a Canon without M-Film such as the 1000D,
Nikon NEF, ...): read with LibRaw (rawpy) and handed to the engine as an MFRAW file, the mosaic
the camera wrote with its levels, white balance and colour matrix. The engine then develops it as
it does a CR2 from M-Film (build/patch_mfr.py describes the file).

Such a card has no roll logs; its frames are grouped by folder and day instead. A CR2 that an
M-Film roll log names is not one of them: it goes to the engine as it is."""

import os
import re
import struct

import numpy as np

try:
    import rawpy
except ImportError:          # the app still works for M-Film cards without it
    rawpy = None

RAW_EXT = (".arw", ".cr2", ".cr3", ".nef", ".nrw", ".dng", ".raf", ".orf", ".rw2", ".pef", ".srw")
FLIP_TO_ORIENT = {0: 1, 3: 3, 5: 8, 6: 6}      # LibRaw's flip -> EXIF orientation
ENGINE_BITS = 14                                # the engine sums 14-bit samples (fos_dev.c)


def available():
    return rawpy is not None


def is_raw(path):
    return path.lower().endswith(RAW_EXT)


def to_mfr(path, out_path):
    """Writes the frame as MFRAW; returns (width, height)."""
    with rawpy.imread(path) as r:
        raw = r.raw_image_visible
        pat = r.raw_pattern
        desc = r.color_desc.decode()
        colour = [[desc[pat[y][x]] for x in range(2)] for y in range(2)]
        if sorted(colour[0] + colour[1]) != ["B", "G", "G", "R"]:
            raise ValueError("geen RGGB-sensor: dit RAW-bestand kan de darkroom niet ontwikkelen")
        # red in an even column, and in the even rows (phase 0) or the odd ones (phase 1)
        ry, rx = next((y, x) for y in range(2) for x in range(2) if colour[y][x] == "R")
        raw = raw[:, rx:]
        phase = ry
        h, w = raw.shape
        raw = raw[: h & ~1, : w & ~1]
        h, w = raw.shape
        black = float(np.mean(r.black_level_per_channel))
        white = float(r.white_level)
        # a 12-bit camera (the 1000D's 3651) to the engine's 14 bits, so its white-level search
        # and its sums see the range they were made for
        shift = max(0, ENGINE_BITS - int(white).bit_length())
        scale = 1 << shift
        wb = list(r.camera_whitebalance[:3])
        if not wb[1]:
            wb = list(r.daylight_whitebalance[:3])
        g = wb[1] or 1.0
        wbi = [int(round(1024 * c / g)) for c in wb]
        xyz = np.asarray(r.rgb_xyz_matrix[:3], dtype=np.float32)
        orient = FLIP_TO_ORIENT.get(int(r.sizes.flip), 1)
        top = min(int(white * scale), (1 << ENGINE_BITS) - 1)
        data = np.minimum(raw.astype(np.uint32) * scale, top).astype("<u2")
    with open(out_path, "wb") as f:
        f.write(b"MFRAW1\0\0")
        f.write(struct.pack("<9i", w, h, orient, int(round(black * scale)), top, wbi[0], wbi[1], wbi[2], phase))
        f.write(xyz.astype("<f4").tobytes())
        f.write(data.tobytes())
    return w, h


def preview_jpeg(path):
    """The JPEG preview inside the RAW file, or None."""
    try:
        with rawpy.imread(path) as r:
            t = r.extract_thumb()
            if t.format == rawpy.ThumbFormat.JPEG:
                return t.data
    except Exception:
        pass
    return None


# ---------------------------------------------------------------- EXIF, read straight from the TIFF

def exif(path):
    """(when "YYYY-MM-DD HH:MM", f-number "5.6", orientation, model)"""
    with open(path, "rb") as f:
        b = f.read(262144)
    if b[:2] not in (b"II", b"MM"):
        return "", "", 1, ""
    e = "<" if b[:2] == b"II" else ">"

    def ifd(off):
        if off + 2 > len(b):
            return {}
        n = struct.unpack_from(e + "H", b, off)[0]
        tags = {}
        for i in range(n):
            p = off + 2 + 12 * i
            if p + 12 > len(b):
                break
            tag, typ, cnt = struct.unpack_from(e + "HHI", b, p)
            tags[tag] = (typ, cnt, p + 8)
        return tags

    def val(t, tag):
        if tag not in t:
            return None
        typ, cnt, p = t[tag]
        if typ == 3:
            return struct.unpack_from(e + "H", b, p)[0]
        off = struct.unpack_from(e + "I", b, p)[0]
        if typ == 2:
            data = b[off:off + cnt] if cnt > 4 else b[p:p + cnt]
            return data.split(b"\0")[0].decode(errors="replace").strip()
        if typ == 5 and off + 8 <= len(b):
            n, d = struct.unpack_from(e + "II", b, off)
            return n / d if d else None
        return off

    t0 = ifd(struct.unpack_from(e + "I", b, 4)[0])
    orient = val(t0, 0x0112) or 1
    model = val(t0, 0x0110) or ""
    when = val(t0, 0x0132) or ""
    fnum = None
    ex = val(t0, 0x8769)
    if ex:
        te = ifd(ex)
        when = val(te, 0x9003) or when
        fnum = val(te, 0x829D)
    m = re.match(r"(\d{4}):(\d{2}):(\d{2}) (\d{2}):(\d{2})", when or "")
    when = f"{m[1]}-{m[2]}-{m[3]} {m[4]}:{m[5]}" if m else ""
    fstop = (f"{fnum:.1f}".rstrip("0").rstrip(".") if fnum else "")
    return when, fstop, orient, model


def tag_of(model, path):
    """A short name for the output folders: SONY for an ARW (as before), else the model, "EOS1000D" """
    if path.lower().endswith(".arw"):
        return "SONY"
    m = re.sub(r"^(Canon|NIKON CORPORATION|NIKON|FUJIFILM|OLYMPUS.*?|Panasonic|PENTAX|SAMSUNG)\s+", "", model or "", flags=re.I)
    return re.sub(r"[^A-Za-z0-9]", "", m).upper() or "RAW"


def scan(root, skip=()):
    """The RAW frames on a card (or in a folder) as 'rolls', one per folder, day and camera.
    skip: paths (normcase) of frames that belong to M-Film rolls."""
    dcim = os.path.join(root, "DCIM") if os.path.isdir(os.path.join(root, "DCIM")) else root
    skip = set(skip)
    rolls = {}
    for folder, _, files in os.walk(dcim):
        for name in sorted(files):
            path = os.path.join(folder, name)
            if not is_raw(name) or os.path.normcase(os.path.abspath(path)) in skip:
                continue
            try:
                when, fstop, _, model = exif(path)
            except Exception:
                when, fstop, model = "", "", ""
            day = when[:10] or "undated"
            tag = tag_of(model, path)
            key = f"X-{tag}-{os.path.basename(folder)}-{day}"
            roll = rolls.setdefault(key, {"id": key, "kind": "raw", "tag": tag, "folder": os.path.basename(folder),
                                          "day": day, "model": model, "frames": []})
            roll["frames"].append({"name": name, "path": path, "kind": "raw", "when": when, "fstop": fstop,
                                   "mfr": True})
    out = []
    for key in sorted(rolls):
        r = rolls[key]
        r["frames"].sort(key=lambda f: (f["when"], f["name"]))
        for i, f in enumerate(r["frames"], 1):
            f["no"] = i
        out.append(r)
    return out
