"""A roll's contact sheet: its prints in strips, as the negatives lie on paper, with the
film's name and the frame numbers along the edges in the stock's orange. A frame shot
upright lies on its side, as it does on the film."""

import os
from PIL import Image, ImageDraw, ImageFont

EDGE = (232, 146, 52)
STRIP = (22, 18, 16)
PAPER = (246, 243, 236)
INK = (40, 36, 32)


def _font(size):
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_sheet(prints, out_path, film_name, title, xpan=False):
    """prints: [(frame number, jpeg path)]. Writes out_path (JPEG) and returns it, or None."""
    prints = [(n, p) for n, p in prints if os.path.isfile(p)]
    if not prints:
        return None
    cols = 3 if xpan else 6
    cell_w = 560 if xpan else 300
    cell_h = round(cell_w * (24 / 65 if xpan else 2 / 3))
    gap, edge = 12, 30
    thumbs = []
    for n, p in prints:
        im = Image.open(p)
        im.draft("RGB", (cell_w * 2, cell_w * 2))
        im = im.convert("RGB")
        if im.height > im.width:
            im = im.transpose(Image.ROTATE_90)
        thumbs.append((n, im.resize((cell_w, cell_h), Image.LANCZOS)))
    rows = (len(thumbs) + cols - 1) // cols
    strip_w = cols * (cell_w + gap) + gap
    strip_h = cell_h + 2 * edge
    margin, title_h, row_gap = 60, 100, 26
    sheet = Image.new("RGB", (strip_w + 2 * margin, title_h + rows * (strip_h + row_gap) + margin - row_gap), PAPER)
    d = ImageDraw.Draw(sheet)
    title = f"{title}   {film_name}" + ("   X-Pan" if xpan else "")
    d.text((margin, 34), title, fill=INK, font=_font(32))
    fe, fn = _font(15), _font(16)
    for r in range(rows):
        y0 = title_h + r * (strip_h + row_gap)
        d.rectangle([margin, y0, margin + strip_w, y0 + strip_h], fill=STRIP)
        for c in range(cols):
            i = r * cols + c
            if i >= len(thumbs):
                break
            n, im = thumbs[i]
            x = margin + gap + c * (cell_w + gap)
            sheet.paste(im, (x, y0 + edge))
            ty = y0 + edge + cell_h + 7
            d.text((x + 4, ty), str(n), fill=EDGE, font=fn)
            tx = x + 30                     # the edge print's arrow, drawn: not every font has it
            d.polygon([(tx, ty + 3), (tx, ty + 14), (tx + 8, ty + 8)], fill=EDGE)
            if c % 2 == 0:
                d.text((x + 6, y0 + 7), film_name.upper(), fill=EDGE, font=fe)
    sheet.save(out_path, quality=90)
    return out_path
