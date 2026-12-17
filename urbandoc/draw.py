"""Drawing primitives. All coordinates are millimetres from the top-left of a spread.

Primitive formats (consumed by indesign/book_template.jsx):
  ['r',x0,y0,x1,y1,fill,stroke,sw,opacity]   rectangle
  ['l',x0,y0,x1,y1,colour,width,dash]         line
  ['o',cx,cy,r,fill]                          circle
  ['i',x0,y0,x1,y1,path]                      placed image
  ['t',cx,cy,w,h,text,pt,colour,bold,align,valign,rot]   text frame (rot 0/90/270)
"""
NAVY = "#1F2A44"
ORANGE = "#E67E22"
GREY = "#666666"


class Canvas(object):
    def __init__(self, n_spreads):
        self.spreads = [[] for _ in range(n_spreads)]

    def add(self, si, *a):
        self.spreads[si].append(list(a))

    def T(self, si, x, y, w, h, s, pt=8, col="#222222", bold=False, al="l", va="t", rot=0):
        self.add(si, "t", x + w / 2.0, y + h / 2.0, w, h, s, pt, col, bold, al, va, rot)

    def Rc(self, si, x0, y0, x1, y1, fill, stroke=None, sw=0.25, op=100):
        self.add(si, "r", x0, y0, x1, y1, fill, stroke, sw, op)

    def Ln(self, si, x0, y0, x1, y1, col="#999999", w=0.3, dash=False):
        self.add(si, "l", x0, y0, x1, y1, col, w, dash)

    def Im(self, si, x0, y0, x1, y1, path):
        self.add(si, "i", x0, y0, x1, y1, path)

    def Ph(self, si, x0, y0, x1, y1, label):
        """Placeholder box for something the user still has to supply."""
        self.Rc(si, x0, y0, x1, y1, "#F4F5F8", "#B9BED0", 0.4)
        self.Ln(si, x0, y0, x1, y1, "#DDE0EA", 0.3)
        self.Ln(si, x0, y1, x1, y0, "#DDE0EA", 0.3)
        self.T(si, x0 + 4, (y0 + y1) / 2.0 - 4, x1 - x0 - 8, 8, label, 8, GREY, False, "c", "m")

    def header(self, si, xo, title, sub=None):
        self.Rc(si, xo, 0, xo + 210, 24, NAVY)
        self.T(si, xo + 12, 7, 186, 9, title, 15, "#FFFFFF", True, "l", "m")
        self.Rc(si, xo + 12, 26, xo + 38, 26.8, ORANGE)
        if sub:
            self.T(si, xo + 12, 15.5, 186, 6, sub, 7.5, "#D7DCEB")

    def label(self, si, x, y, s, w=186):
        self.T(si, x, y, w, 5, s, 8, NAVY, True, "l", "m")

    def footer(self, si, xo, left, number, right_page):
        txt = "%s  \u00b7  %s" % (number, left) if not right_page else "%s  \u00b7  %s" % (left, number)
        self.T(si, xo + 12, 290.5, 186, 4, txt, 6.5, GREY, False, "r" if right_page else "l", "m")


def text_colour(fill):
    return "#222222" if fill.upper() in ("#D6B84C", "#EEEEEE", "#BDBDBD", "#D9DCE3", "#E9EBF0") else "#FFFFFF"


def hstack(c, si, x, y, w, h, label, segs, total, unit=" m"):
    c.T(si, x, y, 38, h, label, 7.5, NAVY, True, "l", "m")
    bx, bw, cx = x + 40, w - 40, x + 40
    for name, val, col in segs:
        if val <= 0 or not total:
            continue
        sw = bw * val / total
        c.Rc(si, cx, y, cx + sw, y + h, col, "#FFFFFF", 0.3)
        txt = ("%s %.1f%s" % (name, val, unit)) if sw > 26 else ("%.1f" % val if sw > 9 else "")
        if txt:
            c.T(si, cx, y, sw, h, txt, 6.5, text_colour(col), True, "c", "m")
        cx += sw


def legend(c, si, x, y, items, cw=30):
    for i, (n, col) in enumerate(items):
        c.Rc(si, x + i * cw, y + 0.6, x + i * cw + 3.2, y + 3.8, col)
        c.T(si, x + i * cw + 4.4, y, cw - 5, 4.4, n, 6.5, "#333333", False, "l", "m")


def table(c, si, x, y, colw, rowh, rows, hdr=1, hdrh=None, bold_last=False):
    yy = y
    for ri, row in enumerate(rows):
        h = hdrh if (ri < hdr and hdrh) else rowh
        xx = x
        for ci, cell in enumerate(row):
            fill = NAVY if ri < hdr else ("#F2F4F8" if ri % 2 == 0 else "#FFFFFF")
            if bold_last and ri == len(rows) - 1:
                fill = "#DDE2EE"
            c.Rc(si, xx, yy, xx + colw[ci], yy + h, fill, "#D5D9E3", 0.2)
            col = "#FFFFFF" if ri < hdr else "#222222"
            c.T(si, xx + 1.2, yy, colw[ci] - 2.4, h, str(cell), 6.6, col,
                (ri < hdr) or (bold_last and ri == len(rows) - 1), "l" if ci == 0 else "c", "m")
            xx += colw[ci]
        yy += h
    return yy


def colchart(c, si, x, y, w, h, cats, series, vmax, fmt, colfn=None, steps=4):
    """Grouped column chart. y = top of plot area, h = plot height."""
    for k in range(steps + 1):
        gy = y + h - h * k / float(steps)
        c.Ln(si, x, gy, x + w, gy, "#E1E4EC", 0.2)
        c.T(si, x - 9, gy - 2, 8, 4, fmt(vmax * k / float(steps)), 6, "#777777", False, "r", "m")
    n, ns = len(cats), len(series)
    slot = w / float(n)
    bw = min(slot * 0.8 / ns, 11)
    for i, cat in enumerate(cats):
        sx = x + i * slot + (slot - bw * ns) / 2
        for j, (_, vals, col) in enumerate(series):
            v = vals[i]
            if v is None:          # not observable: draw nothing for this bar
                continue
            bh = h * v / vmax if vmax else 0
            cc = colfn(i, j) if colfn else col
            if v > 0:
                c.Rc(si, sx + j * bw, y + h - bh, sx + (j + 1) * bw, y + h, cc, "#FFFFFF", 0.2)
            c.T(si, sx + j * bw - 3, y + h - bh - 4.2, bw + 6, 4, fmt(v) if v > 0 else "0", 6.3, "#333333", True, "c", "m")
        c.T(si, x + i * slot, y + h + 1, slot, 6, cat, 6.4, NAVY, True, "c", "t")
    c.Ln(si, x, y + h, x + w, y + h, "#555555", 0.4)


def strip(c, si, x, y, w, h, label, buildings, colour_of, total):
    """One coloured segment per building, widths to scale, book number inside."""
    c.T(si, x, y - 4.2, w, 4, label, 7, NAVY, True, "l", "m")
    cx = x
    for b in buildings:
        sw = w * b.width / total
        col = colour_of(b)
        c.Rc(si, cx, y, cx + sw, y + h, col, "#FFFFFF", 0.3)
        c.T(si, cx, y, sw, h, str(b.n), 6.2 if sw > 4 else 4.6, text_colour(col), True, "c", "m")
        cx += sw


def nice_max(v, step=4):
    return int((v + step - 1) // step * step) or step
