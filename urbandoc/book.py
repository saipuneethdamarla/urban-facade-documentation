"""Build the book layout (a list of drawing primitives per spread) from a project file."""
import json
import os

from . import data as D
from . import sheets
from .draw import (Canvas, NAVY, ORANGE, GREY, hstack, legend, table, colchart, strip, nice_max)

M = 12.0  # print margin, mm


def _img_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def _as_image(path, work_dir):
    """Return a PNG/JPG path. A PDF is rasterised (first page) when PyMuPDF is installed."""
    if path.lower().endswith(".pdf"):
        import fitz  # PyMuPDF
        out = os.path.join(work_dir, os.path.splitext(os.path.basename(path))[0] + "_p1.png")
        if not os.path.exists(out):
            page = fitz.open(path)[0]
            page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).save(out)
        return out
    return path


class Project(object):
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.dir = os.path.dirname(self.path)
        with open(self.path, encoding="utf-8") as f:
            self.cfg = json.load(f)
        self.title = self.cfg["title"]
        self.location = self.cfg.get("location", "")
        self.out_dir = os.path.join(self.dir, self.cfg.get("out_dir", "out"))
        self.work_dir = os.path.join(self.out_dir, "links")
        sides_cfg = self.cfg["sides"]
        if not 1 <= len(sides_cfg) <= 4:
            raise D.DataError("a project needs between 1 and 4 sides")
        self.sides = [D.load_side(self.dir, s, D.SIDE_COLOURS[i]) for i, s in enumerate(sides_cfg)]

    def raw(self, rel):
        p = rel if os.path.isabs(rel) else os.path.join(self.dir, rel)
        if not os.path.exists(p):
            raise D.DataError("file not found: %s" % p)
        return p.replace("\\", "/")

    def file(self, rel):
        if not rel:
            return None
        p = rel if os.path.isabs(rel) else os.path.join(self.dir, rel)
        if not os.path.exists(p):
            raise D.DataError("file not found: %s" % p)
        os.makedirs(self.work_dir, exist_ok=True)
        return _as_image(p, self.work_dir).replace("\\", "/")


def build(project_path):
    P = Project(project_path)
    S = P.sides
    ns = len(S)
    use_sheets = ns <= 2 and P.cfg.get("layout", "sheets") == "sheets"
    rows = sheets.plan_rows(P) if use_sheets else []
    nsh = len(rows) if use_sheets else ns          # number of 1.3 spreads
    pages = 9 + 2 * nsh
    spreads = (pages + 1) // 2
    c = Canvas(spreads)
    warnings = []

    sec = {"site": "1.1  Site Plan", "elev": "1.2  Street Elevations", "an": "1.3  Street Analysis",
           "gf": "1.4  Ground floor analysis", "use": "1.5  Land use and building size",
           "h": "1.6  Building height and street edge", "cl": "1.7  Climate streetscape"}

    def foot(si, xo, section, page_no, right):
        c.footer(si, xo, "%s  \u00b7  %s" % (P.title, section), page_no, right)

    totals = [s.total for s in S]
    nb = [len(s.buildings) for s in S]

    # ------------------------------------------------------------------ page 1: cover
    si = 1
    c.T(si, 12, 18, 186, 5, "FA\u00c7ADE DOCUMENTATION BOOK" + ("  \u00b7  " + P.location.upper() if P.location else ""), 7.5, ORANGE, True)
    c.T(si, 12, 25, 186, 22, P.title, 40, NAVY, True)
    c.T(si, 12, 50, 186, 8, "  \u00b7  ".join(s.name for s in S) + (" elevations \u00b7 the two opposite frontages" if ns == 2 else " elevation"), 11, "#333333")
    c.Rc(si, 12, 62, 40, 62.8, ORANGE)
    parts = ["%s has %d buildings along %.1f m of frontage" % (s.name, n, t) for s, n, t in zip(S, nb, totals)]
    desc = ("%s is documented here as %s. %s. " % (P.title, "one frontage" if ns == 1 else "%d frontages" % ns, "; ".join(parts))
            + "The elevations are the supplied stitched street elevations. "
            "Heights, widths and street-edge distances are estimates unless a value is marked as surveyed. "
            "The analysis records what can be seen from the street; a feature that is not visible is "
            "reported as not observable rather than absent, and nothing is claimed about thermal performance from photographs.")
    if P.cfg.get("notes"):
        desc += "\r" + P.cfg["notes"]
    c.T(si, 12, 70, 122, 48, desc, 7.6, "#222222")
    cw = 62
    for i, (s, n, t) in enumerate(zip(S, nb, totals)):
        y = 70 + i * 26
        c.Rc(si, 136, y, 136 + cw, y + 22, "#F2F4F8", "#D5D9E3", 0.25)
        c.Rc(si, 136, y, 137.4, y + 22, ORANGE)
        c.T(si, 140, y + 2, cw - 6, 4, s.name.upper() + " ELEVATION", 6.4, ORANGE, True, "l", "m")
        c.T(si, 140, y + 8, 18, 11, str(n), 20, NAVY, True, "l", "m")
        c.T(si, 160, y + 8, cw - 28, 11, "buildings\r%.1f m of frontage" % t, 7, "#333333", False, "l", "m")
    km = P.file(P.cfg.get("key_map_image"))
    ky = 126
    if km:
        sz = _img_size(km)
        w = 186.0
        h = w * sz[1] / float(sz[0]) if sz else 110
        if h > 118:
            h = 118.0
            w = h * sz[0] / float(sz[1])
        c.Im(si, 12, ky, 12 + w, ky + h, km)
        ky += h
    else:
        c.label(si, 12, ky - 1, "KEY MAP", 60)
        c.Ph(si, 12, ky + 5, 198, ky + 105, "key map \u00b7 to be placed (project.json: key_map_image)")
        ky += 105
    photos = P.cfg.get("photos", [])[:2]
    pw = 90.0
    ph_ = min(46.0, 283 - ky - 10)
    for i in range(2):
        x = 12 + i * (pw + 6)
        y = ky + 4
        if i < len(photos) and photos[i].get("path"):
            c.Im(si, x, y, x + pw, y + ph_, P.file(photos[i]["path"]))
            c.T(si, x, y + ph_ + 0.6, pw, 4, photos[i].get("caption", ""), 6.3, GREY)
        else:
            c.Ph(si, x, y, x + pw, y + ph_, "photograph \u00b7 to be placed")
    foot(si, 0, "Cover", 1, False)
    # ------------------------------------------------------------------ page 2: site plan
    xo = 210
    c.header(si, xo, "1.1  SITE PLAN")
    sp = P.file(P.cfg.get("site_plan_image"))
    if sp:
        sz = _img_size(sp)
        ar = sz[0] / float(sz[1]) if sz else 1.0
        h = 186 / ar if ar >= 186 / 198.0 else 198
        w = 186 if ar >= 186 / 198.0 else 198 * ar
        c.Im(si, xo + 12 + (186 - w) / 2, 34, xo + 12 + (186 - w) / 2 + w, 34 + h, sp)
    else:
        c.Ph(si, xo + 12, 34, xo + 198, 232, "site plan showing the location of the street \u00b7 map to be placed (project.json: site_plan_image)")
    cols = ns + 1
    cwid = (186 - 6 * (cols - 1)) / float(cols)
    for i, s in enumerate(S):
        x = xo + 12 + i * (cwid + 6)
        c.T(si, x, 238, cwid, 5, s.name.upper(), 8, NAVY, True)
        c.T(si, x, 244, cwid, 36, "%d buildings\r%.1f m frontage\rBook numbers %d to %d" %
            (nb[i], totals[i], min(b.n for b in s.buildings), max(b.n for b in s.buildings)), 7, "#333333")
    x = xo + 12 + ns * (cwid + 6)
    c.T(si, x, 238, cwid, 5, "TO ADD TO THE MAP", 8, NAVY, True)
    c.T(si, x, 244, cwid, 36, "Location\rNorth arrow (only from a reference)\rScale bar\rExtent of the elevations\rNo base map is drawn unless one is supplied.", 7, "#333333")
    foot(si, xo, sec["site"], 2, True)

    # ------------------------------------------------------------------ pages 3-4: elevations
    si = 2
    es = P.cfg.get("elevation_spread")
    if es:
        path = P.raw(es)
        if path.lower().endswith(".pdf"):
            c.add(si, "p", 0, 0, 210, 297, path, 1)
            c.add(si, "p", 210, 0, 420, 297, path, 2)
        else:
            sz = _img_size(path)
            w, h = 396.0, 273.0
            if sz:
                h = min(273.0, w * sz[1] / sz[0])
                w = h * sz[0] / sz[1]
            c.Im(si, 12, 12, 12 + w, 12 + h, path.replace("\\", "/"))
    else:
        c.header(si, 0, "1.2  STREET ELEVATIONS")
        y = 34
        avail = 297 - M - 34 - 6 * ns
        each = avail / float(ns)
        for s in S:
            c.T(si, 12, y, 396, 5, s.name.upper() + "  \u00b7  %d buildings  \u00b7  %.1f m" % (len(s.buildings), s.total), 8, NAVY, True, "l", "m")
            img = P.file(s.elevation)
            if img:
                sz = _img_size(img)
                w, h = 396.0, each - 8
                if sz:
                    h = min(each - 8, 396.0 * sz[1] / sz[0])
                    w = h * sz[0] / sz[1]
                c.Im(si, 12, y + 6, 12 + w, y + 6 + h, img)
            else:
                c.Ph(si, 12, y + 6, 408, y + each - 2, "%s elevation \u00b7 to be placed (project.json: elevation_spread or sides[].elevation_image)" % s.name)
            y += each + 6
    foot(si, 0, sec["elev"], 3, False)
    foot(si, 210, sec["elev"], 4, True)

    # ------------------------------------------------------------------ 1.3 analysis spreads
    if use_sheets:
        sheets.draw(P, c, rows, 3, 5, foot, warnings)
    NAME_H, ROW = 24, None
    trows_ = [("Name / sign", NAME_H), ("Use", 14), ("Width (m)", 11), ("Height (m)", 11), ("Ground floor", 16),
            ("Street edge", 16), ("Shade / projection", 20), ("Air-conditioning", 13), ("Plants", 13)]
    for k, s in enumerate(S if not use_sheets else []):
        si = 3 + k
        pg = 5 + 2 * k
        c.header(si, 0, "1.3  STREET ANALYSIS  \u00b7  " + s.name.upper())
        x0, x1 = 12 + 24, 408.0
        W = x1 - x0
        ey0, ey1 = 32.0, 92.0
        img = P.file(s.elevation)
        if img:
            sz = _img_size(img)
            h = ey1 - ey0
            w = W
            if sz:
                ratio = (sz[0] / float(sz[1]))
                if abs(ratio - W / h) / (W / h) > 0.03:
                    w2 = h * ratio
                    if w2 > W:
                        h = W / ratio
                    else:
                        w = w2
                    warnings.append("%s: elevation aspect ratio differs from the frontage area; columns are aligned to the full width %.0f mm, crop the image to the frontage extent for exact alignment" % (s.name, W))
            c.Im(si, x0, ey0 + ((ey1 - ey0) - h), x0 + w, ey1, img)
        else:
            c.Ph(si, x0, ey0, x1, ey1, "%s elevation \u00b7 to be placed (spans the full frontage width)" % s.name)
        # band + table columns follow building widths
        by0 = ey1 + 2
        c.T(si, 12, by0, 22, 10, "Book no.", 6.6, NAVY, True, "l", "m")
        xs, cx = [], x0
        for b in s.buildings:
            w = W * b.width / s.total
            xs.append((cx, cx + w))
            col = D.USE_COLOURS[b.use]
            c.Rc(si, cx, by0, cx + w, by0 + 10, col, "#FFFFFF", 0.3)
            c.T(si, cx, by0, w, 10, str(b.n), 7 if w > 7 else 5.5, "#FFFFFF" if b.use not in ("Parking",) else "#222222", True, "c", "m")
            cx += w
        ty = by0 + 12
        for label, rh in trows_:
            c.Rc(si, 12, ty, x0 - 1, ty + rh, "#F2F4F8", "#D5D9E3", 0.2)
            c.T(si, 13, ty, x0 - 3, rh, label, 6.4, NAVY, True, "l", "m")
            for b, (ax, bx) in zip(s.buildings, xs):
                txt, fill, on = _cell(label, b)
                c.Rc(si, ax + 0.15, ty + 0.15, bx - 0.15, ty + rh - 0.15, fill, "#FFFFFF", 0.2)
                if (bx - ax) >= 3:
                    c.T(si, (ax + bx) / 2 - rh / 2, ty + rh / 2 - (bx - ax) / 2, rh, bx - ax, txt, min(6.2, max(4.4, (bx - ax) * 0.55)),
                        "#FFFFFF" if on else "#555555", on, "c", "m", 270)
            ty += rh
        c.T(si, 12, ty + 3, 396, 18,
            "Widths and heights are estimates unless marked surveyed. A cell marked \u201cnot observable\u201d means the feature could not be seen in the "
            "supplied images; it does not mean the feature is absent. Marks (air-conditioning, plants, shade) record what is visible only.", 6.8, GREY)
        foot(si, 0, sec["an"] + "  \u00b7  " + s.name, pg, False)
        foot(si, 210, sec["an"] + "  \u00b7  " + s.name, pg + 1, True)

    # ------------------------------------------------------------------ analysis pages 1.4 - 1.7
    base = 3 + nsh
    GT = D.GROUND
    UL = [u for u in D.USES if any(b.use == u for s in S for b in s.buildings)] or ["Other"]
    gtd = [s.count("ground", GT) for s in S]
    usd = [s.count("use", D.USES) for s in S]
    pn = 5 + 2 * nsh

    def skey(si, x, y):
        for i, s in enumerate(S):
            c.Rc(si, x + i * 38, y + 0.6, x + i * 38 + 3.2, y + 3.8, s.colour)
            c.T(si, x + i * 38 + 4.4, y, 32, 4.4, s.name, 6.8, "#333333", False, "l", "m")

    def box(si, x, y, w, h, s, pt=7.4):
        c.Rc(si, x, y, x + w, y + h, "#F2F4F8", "#D5D9E3", 0.25)
        c.Rc(si, x, y, x + 1.2, y + h, ORANGE)
        c.T(si, x + 4, y + 2, w - 7, h - 3, s, pt, "#333333")

    def cat_with_no(d, cats):
        return [k for k in cats + [D.NO] if any(dd[k][0] for dd in d)]

    # --- 1.4 ground floor
    si = base
    c.header(si, 0, "1.4  GROUND FLOOR ANALYSIS")
    c.label(si, 12, 31, "Ground-floor type along each frontage (building by building, widths to scale, book numbers inside)")
    yy = 40
    for s in S:
        strip(c, si, 12, yy, 186, 9, s.name, s.buildings, lambda b: D.GROUND_COLOURS[b.ground], s.total)
        yy += 15
    legend(c, si, 12, yy - 2, [(g, D.GROUND_COLOURS[g]) for g in cat_with_no(gtd, GT)], 28)
    yy += 8
    c.label(si, 12, yy, "Frontage length by ground-floor type (metres, sum of building widths)")
    yy += 7
    for i, s in enumerate(S):
        hstack(c, si, 12, yy, 186, 10, "%s (%.1f m)" % (s.name, totals[i]), [(g, gtd[i][g][1], D.GROUND_COLOURS[g]) for g in GT + [D.NO]], totals[i])
        yy += 13
    yy += 4
    c.label(si, 12, yy, "Number of buildings by ground-floor type", 100)
    skey(si, 108, yy + 0.3)
    cats = cat_with_no(gtd, GT)
    vm = nice_max(max(gtd[i][g][0] for i in range(ns) for g in cats))
    colchart(c, si, 24, yy + 14, 80, 50, cats, [(s.name, [gtd[i][g][0] for g in cats], s.colour) for i, s in enumerate(S)], vm, lambda v: "%d" % round(v))
    hdr = ["Type"] + sum([["bldgs", "m", "%"] for _ in S], [])
    trows = [hdr]
    for g in cats:
        trows.append([g] + sum([[gtd[i][g][0], "%.1f" % gtd[i][g][1], D.pct(gtd[i][g][1], totals[i])] for i in range(ns)], []))
    trows.append(["Total"] + sum([[nb[i], "%.1f" % totals[i], "100%"] for i in range(ns)], []))
    cw_ = max(8, int((88 - 22) / (3.0 * ns)))
    ty = table(c, si, 110, yy + 8, [22] + [cw_] * (3 * ns), 7.4, trows, bold_last=True)
    c.T(si, 110, ty + 1.5, 88, 12, "bldgs = buildings \u00b7 m = frontage length in metres \u00b7 % = share of the side's frontage" +
        "".join(" \u00b7 side %d = %s" % (i + 1, s.name) for i, s in enumerate(S)), 6.2, GREY)
    yy = max(yy + 72, ty + 14)
    c.label(si, 12, yy, "How the types were read")
    defs = [("Open", "Front open to the street when photographed."), ("Recessed", "Entrance set back behind the building line."),
            ("Shuttered", "Shutter or solid front closed."), ("Gate", "A gate or gateway opening."), ("Car park", "Open parking ground.")]
    n = len(defs)
    dw = (186 - 3.5 * (n - 1)) / n
    for i, (nm, df) in enumerate(defs):
        x = 12 + i * (dw + 3.5)
        c.Rc(si, x, yy + 6, x + dw, yy + 24, "#F7F8FB", "#D5D9E3", 0.2)
        c.Rc(si, x, yy + 6, x + dw, yy + 8.2, D.GROUND_COLOURS[nm])
        c.T(si, x + 2, yy + 9, dw - 4, 4.5, nm, 7.4, NAVY, True, "l", "m")
        c.T(si, x + 2, yy + 14, dw - 4, 10, df, 6.4, "#444444")
    big = []
    for i, s in enumerate(S):
        g = max(GT, key=lambda g: gtd[i][g][1])
        big.append("%s \u2013 %s (%.1f m, %s)" % (s.name, g, gtd[i][g][1], D.pct(gtd[i][g][1], totals[i])))
    box(si, 12, yy + 28, 186, 20, "Largest ground-floor type by frontage length: " + "; ".join(big) + ".\rTypes describe the ground floor on the day of the photographs and can change with opening hours.")
    foot(si, 0, sec["gf"], pn, False)

    # --- 1.5 land use
    xo = 210
    c.header(si, xo, "1.5  LAND USE AND BUILDING SIZE")
    X = xo + 12
    c.label(si, X, 31, "Main use along each frontage (building by building, widths to scale, book numbers inside)")
    yy = 40
    for s in S:
        strip(c, si, X, yy, 186, 9, s.name, s.buildings, lambda b: D.USE_COLOURS[b.use], s.total)
        yy += 15
    ucats = cat_with_no(usd, UL)
    legend(c, si, X, yy - 2, [(u, D.USE_COLOURS[u]) for u in ucats], 26)
    yy += 8
    c.label(si, X, yy, "Frontage length by use (metres)")
    yy += 7
    for i, s in enumerate(S):
        hstack(c, si, X, yy, 186, 10, "%s (%.1f m)" % (s.name, totals[i]), [(u, usd[i][u][1], D.USE_COLOURS[u]) for u in D.USES + [D.NO]], totals[i])
        yy += 13
    yy += 4
    c.label(si, X, yy, "Number of buildings by use", 100)
    skey(si, X + 108, yy + 0.3)
    vm = nice_max(max(usd[i][u][0] for i in range(ns) for u in ucats))
    colchart(c, si, X + 14, yy + 14, 172, 40, ucats, [(s.name, [usd[i][u][0] for u in ucats] , s.colour) for i, s in enumerate(S)], vm, lambda v: "%d" % round(v))
    yy += 66
    c.label(si, X, yy, "Building widths (estimated, metres)", 100)
    skey(si, X + 108, yy + 0.3)
    bins = [("under 4", 0, 4), ("4 to 5", 4, 5), ("5 to 6", 5, 6), ("6 to 8", 6, 8), ("8 and over", 8, 999)]
    hist = [[sum(1 for b in s.buildings if lo <= b.width < hi) for _, lo, hi in bins] for s in S]
    vm = nice_max(max(max(h) for h in hist))
    colchart(c, si, X + 10, yy + 14, 82, 38, [b[0] for b in bins], [(s.name, hist[i], s.colour) for i, s in enumerate(S)], vm, lambda v: "%d" % round(v))
    wr = [["Frontage"] + [s.name for s in S], ["Buildings"] + nb,
          ["Mean width (m)"] + ["%.1f" % (t / n) for t, n in zip(totals, nb)],
          ["Narrowest (m)"] + ["%.1f" % min(b.width for b in s.buildings) for s in S],
          ["Widest (m)"] + ["%.1f" % max(b.width for b in s.buildings) for s in S],
          ["Total frontage (m)"] + ["%.1f" % t for t in totals]]
    table(c, si, X + 104, yy + 10, [38] + [max(18, int(48 / ns))] * ns, 8, wr)
    c.T(si, X, 266, 186, 14, "Use is the main use read from the sign or frontage; mixed buildings are listed under the use that is most visible from the street. Widths are as supplied (estimated unless marked surveyed).", 6.8, GREY)
    foot(si, xo, sec["use"], pn + 1, True)

    # --- 1.6 height and edge
    si = base + 1
    c.header(si, 0, "1.6  BUILDING HEIGHT AND STREET EDGE")
    hs = [b.height for s in S for b in s.buildings if b.height is not None]
    hv = nice_max((max(hs) + 1) if hs else 4, 2)
    yy = 31
    for s in S:
        c.label(si, 12, yy, "%s \u2013 estimated building height (m), by book number" % s.name)
        bl = s.buildings
        colchart(c, si, 26, yy + 9, 172, 36, [str(b.n) for b in bl],
                 [("h", [b.height for b in bl], "#888888")], hv,
                 lambda v: "%.1f" % v, colfn=lambda i, j, bl=bl: D.GROUND_COLOURS[bl[i].ground])
        missing = [str(b.n) for b in bl if b.height is None]
        if missing:
            c.T(si, 26, yy + 56, 172, 4, "Height not observable for book no. " + ", ".join(missing), 6.2, GREY)
        yy += 62
    legend(c, si, 54, yy - 3, [(g, D.GROUND_COLOURS[g]) for g in GT], 26)
    c.T(si, 12, yy - 3, 40, 4.4, "Bar colour = ground floor", 6.5, GREY, False, "l", "m")
    yy += 5
    c.label(si, 12, yy, "Street edge: ground between the building line and the street edge")
    yy += 7
    for i, s in enumerate(S):
        eg = s.edge_groups()
        hstack(c, si, 12, yy, 186, 10, s.name, [(n_, sum(b.width for b in g), {"Pavement edge": "#BDBDBD", "Open ground": "#C98B5B", "Car park": "#D6B84C", D.NO: "#D9DCE3"}[n_]) for n_, g in eg], totals[i])
        yy += 13
    legend(c, si, 54, yy, [("Pavement edge (0.5 m or less)", "#BDBDBD"), ("Open ground (more than 0.5 m)", "#C98B5B"), ("Car park", "#D6B84C"), (D.NO, "#D9DCE3")], 46)
    yy += 8

    def avg(v):
        return "%.1f" % (sum(v) / len(v)) if v else "n/o"
    Hs = [[b.height for b in s.buildings if b.height is not None] for s in S]
    hw = [[b.height / b.width for b in s.buildings if b.height is not None] for s in S]
    trows = [["Frontage"] + [s.name for s in S],
             ["Mean height (m)"] + [avg(h) for h in Hs], ["Lowest (m)"] + ["%.1f" % min(h) if h else "n/o" for h in Hs],
             ["Tallest (m)"] + ["%.1f" % max(h) if h else "n/o" for h in Hs],
             ["Mean height / width"] + ["%.2f" % (sum(h) / len(h)) if h else "n/o" for h in hw]]
    for lab_, idx in (("Pavement-edge buildings", 0), ("Open-ground buildings", 1), ("Car-park plots", 2), ("Edge not observable", 3)):
        trows.append([lab_] + [str(len(s.edge_groups()[idx][1])) for s in S])
    table(c, si, 12, yy, [58] + [max(24, int(64 / ns))] * ns, 7.2, trows)
    c.T(si, 142, yy, 56, 56, "Edge distances are as supplied; pavement edge means the building line meets the pavement (0.5 m or less).\rHeights are estimates unless marked surveyed. n/o = not observable (left out of the figures).", 6.8, GREY)
    foot(si, 0, sec["h"], pn + 2, False)

    # --- 1.7 climate
    xo = 210
    X = xo + 12
    c.header(si, xo, "1.7  CLIMATE STREETSCAPE")
    MK = [("Shade / projection", "shade", "#E67E22"), ("Air-conditioning", "ac", "#17A2B8"), ("Plants", "plants", "#2E8B57")]
    c.label(si, X, 31, "Share of the buildings where each mark could be judged and was seen (%)", 120)
    skey(si, X, 38)
    ser = []
    for s in S:
        vals = []
        for _, f, _ in MK:
            seen, known = s.mark(f)
            vals.append(100.0 * seen / known if known else 0)
        ser.append((s.name, vals, s.colour))
    colchart(c, si, X + 12, 52, 92, 60, [a for a, _, _ in MK], ser, 100, lambda v: "%d%%" % round(v))
    trows = [["Mark"] + [s.name for s in S]]
    for nm, f, _ in MK:
        row = [nm]
        for s in S:
            seen, known = s.mark(f)
            row.append("%d of %d \u00b7 %s" % (seen, known, D.pct(seen, known)) if known else "not observable")
        trows.append(row)
    ty = table(c, si, X + 112, 44, [24] + [max(22, int(62 / ns))] * ns, 9, trows)
    c.T(si, X + 112, ty + 3, 74, 26, "Counts are buildings on which the mark was seen, out of the buildings where it could be judged. A mark that was not seen is not observable in the supplied images rather than absent.", 6.8, GREY)
    c.label(si, X, 124, "Mark on each building (coloured = seen, light grey = not seen, darker grey = not observable)")
    yy = 132
    for s in S:
        bl = s.buildings
        cw2 = min(7.2, 160.0 / len(bl))
        x0 = X + 24
        c.T(si, X, yy, 24, 5, s.name, 7, NAVY, True, "l", "m")
        for j, b in enumerate(bl):
            c.T(si, x0 + j * cw2, yy, cw2, 4.4, str(b.n), 6, "#555555", True, "c", "m")
        for i, (nm, f, col) in enumerate(MK):
            c.T(si, X, yy + 5 + i * 6.4, 24, 5.5, nm.split(" ")[0], 6.5, "#333333", False, "l", "m")
            for j, b in enumerate(bl):
                v = getattr(b, f)
                c.Rc(si, x0 + j * cw2 + 0.4, yy + 5.4 + i * 6.4, x0 + (j + 1) * cw2 - 0.4, yy + 5 + i * 6.4 + 5.2,
                     col if v is True else ("#E9EBF0" if v is False else "#BFC3CF"))
        yy += 30
    legend(c, si, X + 24, yy, [("Seen", "#2E8B57"), ("Not seen", "#E9EBF0"), (D.NO, "#BFC3CF")], 30)
    box(si, X, yy + 8, 186, 26, "Marks record what is visible in the supplied images: shade-giving projections (balconies, canopies, awnings, cornices), air-conditioning units on the frontage and plants at street level.\r"
        "No sun or shade performance, temperature or thermal performance is claimed from photographs; these counts are a visual inventory only.", 7.6)
    foot(si, xo, sec["cl"], pn + 3, True)
    return P, c, pages, warnings


def _cell(label, b):
    """text, fill, is-on for one table cell."""
    NOCOL = "#D9DCE3"
    OFF = "#EEEEEE"
    if label == "Name / sign":
        return (b.name or "\u2013"), "#FFFFFF", False
    if label == "Use":
        return b.use, D.USE_COLOURS[b.use], b.use != D.NO
    if label == "Width (m)":
        return "%.1f" % b.width, "#1F2A44", True
    if label == "Height (m)":
        return ("%.1f" % b.height) if b.height is not None else "n/o", "#1F2A44" if b.height is not None else NOCOL, b.height is not None
    if label == "Ground floor":
        return b.ground, D.GROUND_COLOURS[b.ground], b.ground != D.NO
    if label == "Street edge":
        if b.car_park:
            return "car park", "#D6B84C", False
        if b.edge is None:
            return D.NO.lower(), NOCOL, False
        return ("pavement" if b.edge <= 0.5 else "open %.1f m" % b.edge), ("#BDBDBD" if b.edge <= 0.5 else "#C98B5B"), b.edge > 0.5
    if label == "Shade / projection":
        if b.projection:
            return b.projection, "#E67E22", True
        if b.shade is True:
            return "shade seen", "#E67E22", True
        return ("none seen", OFF, False) if b.shade is False else ("not observable", NOCOL, False)
    if label == "Air-conditioning":
        return ("AC seen", "#17A2B8", True) if b.ac else (("none seen", OFF, False) if b.ac is False else ("not observable", NOCOL, False))
    if label == "Plants":
        return ("plants", "#2E8B57", True) if b.plants else (("none seen", OFF, False) if b.plants is False else ("not observable", NOCOL, False))
    return "", "#FFFFFF", False


def write_spec(project_path):
    P, c, pages, warnings = build(project_path)
    os.makedirs(P.out_dir, exist_ok=True)
    spec = os.path.join(P.out_dir, "book_spec.json")
    with open(spec, "w", encoding="utf-8") as f:
        json.dump({"title": P.title, "pages": pages, "spreads": c.spreads}, f)
    return P, spec, pages, warnings
