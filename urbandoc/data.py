"""Street-side data: loading, validation and statistics.

Rule used everywhere: a value that is not supplied (null / missing) is reported as
"not observable" and is left out of counts and averages. It is never guessed.
"""
import json

USES = ["F&B", "Retail", "Service", "Shophouse", "Office", "Parking", "Gate", "Residential", "Other"]
GROUND = ["Open", "Recessed", "Shuttered", "Gate", "Car park"]
NO = "Not observable"

USE_COLOURS = {"F&B": "#5B7BD5", "Retail": "#4FB3D1", "Service": "#2F5DA8", "Shophouse": "#A8A8A8",
               "Office": "#8E7CC3", "Parking": "#D6B84C", "Gate": "#C98B5B", "Residential": "#7DBE8A",
               "Other": "#B58AA5", NO: "#D9DCE3"}
GROUND_COLOURS = {"Open": "#5BA36B", "Recessed": "#7F93C9", "Shuttered": "#8F8F8F", "Gate": "#C98B5B",
                  "Car park": "#D6B84C", NO: "#D9DCE3"}
SIDE_COLOURS = ["#1F2A44", "#17A2B8", "#E67E22", "#2E8B57"]


class DataError(ValueError):
    pass


def _norm(value, allowed, field, n, side):
    if value is None or value == "":
        return NO
    for a in allowed:
        if str(value).strip().lower() == a.lower():
            return a
    raise DataError("%s building %s: %s=%r is not one of %s (use null if it cannot be seen)"
                    % (side, n, field, value, ", ".join(allowed)))


def _flag(value):
    """true / false / null -> True / False / None (None = not observable)."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    raise DataError("marks (ac, plants, shade) must be true, false or null, got %r" % (value,))


class Building(object):
    def __init__(self, raw, side):
        self.n = raw.get("n")
        if self.n is None:
            raise DataError("%s: every building needs an 'n' (book number)" % side)
        self.name = raw.get("name") or ""
        self.use = _norm(raw.get("use"), USES, "use", self.n, side)
        self.ground = _norm(raw.get("ground_floor"), GROUND, "ground_floor", self.n, side)
        w = raw.get("width_m")
        if w is None or w <= 0:
            raise DataError("%s building %s: width_m is required (it sets the drawing positions)" % (side, self.n))
        self.width = float(w)
        h = raw.get("height_m")
        self.height = float(h) if h is not None else None
        e = raw.get("street_edge_m")
        self.edge = float(e) if e is not None else None      # None = not observable
        self.car_park = self.ground == "Car park"
        self.projection = raw.get("projection") or None
        self.ac = _flag(raw.get("ac"))
        self.plants = _flag(raw.get("plants"))
        self.shade = _flag(raw.get("shade"))
        self.note = raw.get("note") or ""
        self.estimated = bool(raw.get("estimated", True))
        self.corner = bool(raw.get("corner", False))
        self.built = str(raw.get("built")) if raw.get("built") else None   # year label, only if supplied
        xs = raw.get("x_start_m")
        self.x_start = float(xs) if xs is not None else None               # optional position along the street


class Side(object):
    def __init__(self, cfg, buildings, colour):
        self.id = cfg["id"]
        self.name = cfg["name"]
        self.elevation = cfg.get("elevation_image")
        self.colour = colour
        self.offset = float(cfg.get("offset_m", 0.0))      # where the left end of the elevation sits along the street
        self.image_order = list(buildings)                  # data-file order = left-to-right in the elevation image
        self.buildings = sorted(buildings, key=lambda b: b.n)   # charts and strips run by book number

    @property
    def total(self):
        return sum(b.width for b in self.buildings)

    def spans(self):
        """(building, start_m, end_m) measured from the left end of the elevation image."""
        out, x = [], 0.0
        for b in self.image_order:
            a = b.x_start if b.x_start is not None else x
            out.append((b, a, a + b.width))
            x = a + b.width
        return out

    def count(self, field, values):
        out = dict((v, [0, 0.0]) for v in values + [NO])
        for b in self.buildings:
            v = getattr(b, field)
            out[v][0] += 1
            out[v][1] += b.width
        return out

    def mark(self, field):
        seen = sum(1 for b in self.buildings if getattr(b, field) is True)
        known = sum(1 for b in self.buildings if getattr(b, field) is not None)
        return seen, known

    def edge_groups(self):
        pav = [b for b in self.buildings if b.edge is not None and b.edge <= 0.5 and not b.car_park]
        opn = [b for b in self.buildings if b.edge is not None and b.edge > 0.5 and not b.car_park]
        car = [b for b in self.buildings if b.car_park]
        unk = [b for b in self.buildings if b.edge is None and not b.car_park]
        return [("Pavement edge", pav), ("Open ground", opn), ("Car park", car), (NO, unk)]


def load_side(project_dir, cfg, colour):
    path = cfg["data"]
    if not path.startswith("/") and ":" not in path:
        path = project_dir + "/" + path
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    items = raw["buildings"] if isinstance(raw, dict) else raw
    if not items:
        raise DataError("%s: no buildings" % cfg["id"])
    seen = set()
    blds = []
    for r in items:
        b = Building(r, cfg["name"])
        if b.n in seen:
            raise DataError("%s: duplicate building number %s" % (cfg["name"], b.n))
        seen.add(b.n)
        blds.append(b)
    return Side(cfg, blds, colour)


def pct(a, b):
    return "%d%%" % round(100.0 * a / b) if b else "-"
