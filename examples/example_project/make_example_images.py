"""Writes two SYNTHETIC elevation images (flat boxes, one per building) so the example project can be built.
They are placeholders, not drawings of any real street. Replace them with your stitched street elevations."""
import json
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PX = 40  # pixels per metre


def make(data_file, out, order):
    with open(os.path.join(HERE, data_file), encoding="utf-8") as f:
        b = sorted(json.load(f)["buildings"], key=lambda x: x["n"], reverse=order)
    total = sum(x["width_m"] for x in b)
    H = 13.0
    im = Image.new("RGB", (int(total * PX), int(H * PX)), "#EEF1F6")
    d = ImageDraw.Draw(im)
    x = 0.0
    for i, x_ in enumerate(b):
        w = x_["width_m"] * PX
        h = (x_.get("height_m") or 6.0) * PX
        shade = 200 - (i % 3) * 18
        d.rectangle([x + 2, H * PX - h, x + w - 2, H * PX], fill=(shade, shade - 8, shade - 20), outline="#8A8F9C")
        for wy in range(int(H * PX - h + 25), int(H * PX - 90), 70):
            for wx in range(int(x + 14), int(x + w - 30), 46):
                d.rectangle([wx, wy, wx + 24, wy + 34], fill="#9FB4CF")
        x += w
    d.text((6, 6), "SYNTHETIC EXAMPLE ELEVATION", fill="#555555")
    im.save(os.path.join(HERE, out))


make("side_a.json", "elevation_a.png", False)
make("side_b.json", "elevation_b.png", False)
