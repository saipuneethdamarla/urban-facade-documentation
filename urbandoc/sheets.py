"""1.3 Street analysis sheets: the street runs up the page at 1:250 on A4 (1 m = 4 mm), one spread per row.

Left page = first side, right page = second side. Each side has its elevation next to the ground line,
a band of building boxes, and six analysis columns (book no., ground floor, street edge, projection/shade,
AC, plants) whose cells are exactly as long as the building they describe. Tags are drawn on the elevation
for what is recorded in the data file. Nothing is drawn for a value that was not supplied.

Two ways to get the elevation onto the sheet:
  * automatic (default): each side's stitched elevation image is cut into rows and rotated;
  * supplied: sheets.rows[] gives your own sheet images (for example a technical sheet with the plan)
    together with the stretch of street each one covers.
Coordinates here are in "units" (1 unit = 1 m on the ground = 4 mm on paper); H runs across the spread, V runs
up the page.
"""
import math
import os

from . import data as D

U = 4.0            # mm per unit
PH = 74.25         # page height in units
V0 = 1.75          # bottom margin in units
T = 2.0            # column width in units
ROW_LEN = 68.0     # metres of street per sheet
OVERLAP = 8.0
HEAD = [("Book", "no."), ("Ground-floor", "type"), ("Street-edge", "ground"), ("Projection /", "shade seen"),
        ("AC units", "seen"), ("Plants", "seen")]
CELL_LABELS = [None, "Ground floor", "Street edge", "Shade / projection", "Air-conditioning", "Plants"]
TAGC = {"S": "#E67E22", "AC": "#17A2B8", "date": "#8E44AD", "tag": "#2E8B57"}
NAVY = "#1F2A44"


def _extent(s):
    return max(e for _, _, e in s.spans())


def plan_rows(P):
    """Rows of street shown on the sheets: [{xmin,xmax,image,box_mm}]."""
    sh = P.cfg.get("sheets") or {}
    if sh.get("rows"):
        return [dict(xmin=float(r["x_range_m"][0]), xmax=float(r["x_range_m"][1]), image=r.get("image"),
                     box_mm=r.get("box_mm")) for r in sh["rows"]]
    lo = min(s.offset for s in P.sides)
    hi = max(s.offset + _extent(s) for s in P.sides)
    n = max(1, int(math.ceil((hi - lo + 8.0 - ROW_LEN) / (ROW_LEN - OVERLAP))) + 1)
    return [dict(xmin=lo - 8.0 + k * (ROW_LEN - OVERLAP), xmax=lo - 8.0 + k * (ROW_LEN - OVERLAP) + ROW_LEN,
                 image=None, box_mm=None) for k in range(n)]


def _positions(side_index, s):
    """(building, XA, XB) along the shared street axis. Side 0 runs with its image, side 1 against it."""
    L = _extent(s)
    out = []
    for b, a, e in s.spans():
        if side_index == 0:
            out.append((b, s.offset + a, s.offset + e))
        else:
            out.append((b, s.offset + L - e, s.offset + L - a))
    return out


def fit_pt(s, length, maxpt=8.0, minpt=4.6):
    return max(minpt, min(maxpt, (length - 0.25) / (0.053 * max(1, len(s)))))


def draw(P, c, rows, first_si, first_page, foot, warnings):
    from .book import _cell
    S = P.sides
    sh = P.cfg.get("sheets") or {}
    lines = sh.get("line_h_units") or ([30.0, 75.0] if len(S) == 2 else [30.0])
    supplied = bool(sh.get("rows"))
    pos = [_positions(i, s) for i, s in enumerate(S)]
    n_rows = len(rows)
    img_cache = {}

    for k, row in enumerate(rows):
        si = first_si + k
        xmin, xmax = row["xmin"], row["xmax"]

        def V(X):
            return V0 + (X - xmin)
        mn = xmin + OVERLAP / 2.0 if k > 0 else -1e9
        mx = xmax - OVERLAP / 2.0 if k < n_rows - 1 else 1e9

        def R(h0, v0, h1, v1, fill, stroke=None, sw=0.3, op=100):
            c.Rc(si, h0 * U, (PH - max(v0, v1)) * U, h1 * U, (PH - min(v0, v1)) * U, fill, stroke, sw, op)

        def TX(h, v, s_, pt, col, rot=0, blen=None, bold=False, al="c"):
            w = blen * U if blen else 40.0
            hh = pt * 0.3528 * 1.7
            c.add(si, "t", h * U + (w / 2.0 if al == "l" else 0), (PH - v) * U, w, hh, s_, pt, col, bold,
                  "l" if al == "l" else "c", "m", rot if rot in (90, 270) else 0)

        # ---- elevation images for this row
        if supplied:
            if row.get("image"):
                l, t, w, h = row["box_mm"]
                c.Im(si, l, t, l + w, t + h, P.file(row["image"]))
        else:
            from PIL import Image
            for i, s in enumerate(S):
                hg, L = lines[i], _extent(s)
                img = P.file(s.elevation)
                ca, cb = max(xmin, s.offset), min(xmax, s.offset + L)
                if cb - ca < 0.5:
                    continue
                if not img:
                    h0, h1 = (hg - 10, hg) if i == 0 else (hg, hg + 10)
                    R(h0, V(ca), h1, V(cb), "#F4F5F8", "#B9BED0", 0.4)
                    TX((h0 + h1) / 2.0, (V(ca) + V(cb)) / 2.0, "%s elevation · to be placed" % s.name, 6.5, "#777777", 90 if i == 0 else 270, 40)
                    continue
                if img not in img_cache:
                    img_cache[img] = Image.open(img).convert("RGB")
                im = img_cache[img]
                sc = im.size[0] / L
                hm = im.size[1] / sc
                if i == 0:
                    x0, x1, tr = (ca - s.offset) * sc, (cb - s.offset) * sc, Image.ROTATE_270 if False else Image.ROTATE_90
                else:
                    x0, x1, tr = (s.offset + L - cb) * sc, (s.offset + L - ca) * sc, Image.ROTATE_270
                crop = im.crop((int(round(x0)), 0, int(round(x1)), im.size[1])).transpose(tr)
                os.makedirs(P.work_dir, exist_ok=True)
                fn = os.path.join(P.work_dir, "sheet_%d_side%d.jpg" % (k + 1, i + 1)).replace("\\", "/")
                crop.save(fn, quality=92)
                h0, h1 = (hg - hm, hg) if i == 0 else (hg, hg + hm)
                c.Im(si, h0 * U, (PH - V(cb)) * U, h1 * U, (PH - V(ca)) * U, fn)
            if len(S) == 2:
                R(lines[0] + 5.2, V(xmin) + 4.0, lines[1] - 5.2, V(xmax), "#F4F5F8", "#B9BED0", 0.3)
                TX((lines[0] + lines[1]) / 2.0, (V(xmin) + 4.0 + V(xmax)) / 2.0,
                   "road / plan of the street · not supplied (project.json: sheets.rows[].image)", 6.5, "#777777", 90, 60)

        # ---- per side overlay
        for i, s in enumerate(S):
            hg = lines[i]
            d = -1 if i == 0 else 1                      # direction of the building heights on the page
            rot = 90 if i == 0 else 270
            maxh = max([b.height for b in s.buildings if b.height] or [10.0])
            imgm = None
            if not supplied and s.elevation:
                from PIL import Image
                with Image.open(P.file(s.elevation)) as im_:
                    imgm = im_.size[1] / (im_.size[0] / _extent(s))
                if k == 0 and (imgm < 0.8 * maxh or imgm > 1.8 * maxh + 3):
                    warnings.append("%s: the elevation image is %.1f m tall at the scale set by its width and the building widths, "
                                    "but the tallest building is %.1f m; check that the image is cropped to the frontage" % (s.name, imgm, maxh))
            edge = hg + d * ((imgm or maxh) + 0.5)
            cx0 = edge - 12.0 if i == 0 else edge
            if supplied:
                cx0 = float(sh.get("columns_h_units", [6.6, 86.5])[i])
            if k == 0 and (cx0 < 3.0 or cx0 + 12.0 > 102.0):
                warnings.append("%s: the building height leaves no room for the analysis columns inside the page margins" % s.name)

            def colx(kk):
                return (cx0 + (5 - kk) * T) if i == 0 else (cx0 + kk * T)
            last_end = first_start = None
            for b, XA, XB in pos[i]:
                if XB <= xmin + 0.2 or XA >= xmax - 0.2:
                    continue
                mine = mn <= (XA + XB) / 2.0 < mx
                ca, cb = max(XA, xmin + 0.05), min(XB, xmax - 0.05)
                if mine:
                    last_end = XB if last_end is None else max(last_end, XB)
                    first_start = XA if first_start is None else min(first_start, XA)
                L = cb - ca
                if not mine and L < 2.0:
                    continue
                h = b.height or 0.0
                if b.ground != D.NO:                      # ground-floor tint, 4 m high
                    R(hg, V(ca), hg + d * 4.0, V(cb), D.GROUND_COLOURS[b.ground], None, 0.3, 40)
                hp = hg + d * h
                inside = -d

                def tagbox(v0, v1, hoff, col, s_):
                    if v0 < V(xmin) or v1 > V(xmax) - 0.2 or h <= 0:
                        return
                    h0 = hp + inside * hoff
                    h1 = h0 + inside * 1.2
                    R(h0, v0, h1, v1, col)
                    TX((h0 + h1) / 2.0, (v0 + v1) / 2.0, s_, 5, "#FFFFFF", rot, v1 - v0, True)
                v = V(XA) + 0.3
                if b.projection or b.shade:
                    tagbox(v, v + 1.5, 0.3, TAGC["S"], "S")
                    v += 1.7
                if b.ac:
                    tagbox(v, v + 2.4, 0.3, TAGC["AC"], "AC")
                cxv = V((XA + XB) / 2.0)
                if b.built:
                    tagbox(cxv - 1.4, cxv + 1.4, 1.7, TAGC["date"], b.built)
                tg = "corner" if b.corner else ("gate" if b.use == "Gate" else ("gap" if b.use == "Parking" else None))
                if tg:
                    tagbox(cxv - 1.4, cxv + 1.4, 1.7, TAGC["tag"], tg)
                if b.plants and V(XA) + 0.5 < V(xmax):
                    hc = hg + d * 0.9
                    c.add(si, "o", hc * U, (PH - (V(XA) + 0.7)) * U, 0.5 * U, TAGC["tag"])
                    TX(hc, V(XA) + 0.7, "P", 5, "#FFFFFF", rot, 1, True)
                # ---- band of building boxes on the road side of the ground line (automatic mode only)
                if not supplied and L >= 1.0:
                    cells = [("+%.1f m" % h if b.height else "n/o", D.USE_COLOURS[b.use], "#FFFFFF", (0, 1.5)),
                             (b.name or "–", "#FFFFFF", "#333333", (1.5, 3.0)),
                             ("%.1f m%s" % (b.width, " (est.)" if b.estimated else ""), "#FFFFFF", NAVY, (3.0, 4.6))]
                    for txt, fl, tc, (o0, o1) in cells:
                        h0, h1 = hg - d * o0, hg - d * o1
                        R(h0, V(ca) + 0.03, h1, V(cb) - 0.03, fl, "#BFC3CF", 0.15)
                        TX((h0 + h1) / 2.0, V((ca + cb) / 2.0), txt, fit_pt(txt, L, 6.5, 3.6), tc, rot, L, False)
                # ---- analysis cells
                vals = [(str(b.n), NAVY, True)]
                for lab in CELL_LABELS[1:]:
                    t_, f_, on = _cell(lab, b)
                    if lab == "Shade / projection" and not b.projection and b.shade is True:
                        t_ = "projection"
                    vals.append((t_, f_, on))
                for kk, (txt, fl, on) in enumerate(vals):
                    x = colx(kk)
                    R(x + 0.04, V(ca) + 0.04, x + T - 0.04, V(cb) - 0.04, fl, "#FFFFFF", 0.3)
                    TX(x + T / 2.0, V((ca + cb) / 2.0), txt, fit_pt(txt, L), "#FFFFFF" if on else "#777777", rot, L, on)
            # ---- column headers in a free end of the sheet
            gap = None
            if first_start is not None and k == 0 and V(first_start) - V(xmin) >= 5.0:
                gap = (V(xmin) + 0.1, V(first_start) - 0.3)
            elif last_end is not None and k == n_rows - 1 and V(xmax) - V(last_end) >= 5.0:
                gap = (V(last_end) + 0.3, V(xmax) - 0.1)
            if gap:
                g0, g1 = gap
                sg = 1 if i == 0 else -1
                for kk, (a, bb) in enumerate(HEAD):
                    x = colx(kk)
                    TX(x + T / 2.0 - 0.45 * sg, (g0 + g1) / 2.0, a, 6.0, NAVY, rot, g1 - g0, True)
                    TX(x + T / 2.0 + 0.45 * sg, (g0 + g1) / 2.0, bb, 6.0, NAVY, rot, g1 - g0, True)
            # ---- side title in the outer margin
            tx = (cx0 - 2.2) if i == 0 else (cx0 + 12.0 + 2.2)
            c.add(si, "t", tx * U, 12 + 60.0, 120.0, 8.0, s.name.upper() + " - ANALYSIS", 18, NAVY, True, "l", "m", 90)
        a_page = first_page + 2 * k
        foot(si, 0, "1.3  Street analysis", a_page, False)
        foot(si, 210, "1.3  Street analysis", a_page + 1, True)
        c.T(si, 210 + 12, 4.5, 186, 4.5,
            "Sheet %d of %d · scale 1:250 on A4 (1 m = 4 mm) · widths and heights are estimates unless marked surveyed · "
            "marks show what is seen, not what is absent · no sun or shade performance is claimed" % (k + 1, n_rows), 5.4, "#666666", False, "l", "m")
