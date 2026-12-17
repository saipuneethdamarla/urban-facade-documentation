# Data format

A project is one `project.json` plus one data file per street side.

## project.json
```json
{
  "title": "Example Street",
  "location": "Example Town",
  "notes": "optional free text added to the cover description",
  "sides": [
    {"id": "a", "name": "North side", "data": "side_a.json", "elevation_image": "north_elevation.png"},
    {"id": "b", "name": "South side", "data": "side_b.json", "elevation_image": "south_elevation.png"}
  ],
  "elevation_spread": null,
  "layout": "sheets",
  "key_map_image": null,
  "site_plan_image": null,
  "photos": [{"path": "photo1.jpg", "caption": "North side, corner end"}],
  "out_dir": "out"
}
```
* 1 to 4 sides. The 1.3 sheet layout is for 1 or 2 sides; more sides use a plain table layout.
* `elevation_spread`: optional. A 2-page PDF (page 1 left, page 2 right) or one image for the whole 1.2 spread. PDFs are placed as linked PDFs.
* `layout`: `"sheets"` (default for 1-2 sides) or `"table"`.
* `offset_m` on a side: where the left end of that side's elevation sits along the street (default 0). Use it when the two frontages do
  not start at the same point.
* `elevation_image`: PNG/JPG, or a PDF (first page, needs PyMuPDF). **Crop it to the frontage extent**: the
  1.3 table columns are spaced by building width across the full image width, so a cropped image lines up.
* Any image left `null` becomes a labelled placeholder box. Nothing is drawn or invented in its place.

## side data file
```json
{"buildings": [
  {"n": 1, "name": "sign or name", "use": "Retail", "width_m": 5.7, "height_m": 7.4,
   "ground_floor": "Recessed", "street_edge_m": 0.5,
   "projection": "balcony", "shade": true, "ac": false, "plants": true, "estimated": true}
]}
```
| field | values | missing / null means |
|---|---|---|
| `n` | book number, unique | required |
| `width_m` | metres along the frontage | **required** (it positions the columns) |
| `use` | F&B, Retail, Service, Shophouse, Office, Parking, Gate, Residential, Other | not observable |
| `ground_floor` | Open, Recessed, Shuttered, Gate, Car park | not observable |
| `height_m` | metres | not observable (left out of means) |
| `street_edge_m` | metres from building line to street edge (0.5 or less = pavement edge) | not observable |
| `projection` | text, e.g. balcony, canopy | – |
| `shade`, `ac`, `plants` | `true`, `false`, `null` | null = not observable |

Buildings are listed in the order they appear **left to right in the elevation image**.
Numbers outside these lists are rejected with an error that names the building, so typos do not slip through.

Optional building fields: `corner` (true draws a "corner" tag), `built` (a year label, only if you know it),
`x_start_m` (start of the building measured from the left end of the elevation; default = the previous building's end).

## How the two sides share a sheet
The first side runs with its image (left of the image = start of the street axis). The second side is drawn against it,
as if both elevations were folded out from the road: the left end of the second image is at the far end of the street axis.
Opposite buildings therefore line up when the two images are taken as seen from the road. If a side is the other way round, reverse the
order of its data file and its image, or set `offset_m`.

## Using your own technical sheet for 1.3
```json
"sheets": {
  "line_h_units": [28.85, 70.25],
  "columns_h_units": [6.6, 86.5],
  "rows": [
    {"image": "sheet_row1.jpg", "x_range_m": [-6.2, 64.6], "box_mm": [77, 6.8, 266.8, 283.2]},
    {"image": "sheet_row2.jpg", "x_range_m": [52.7, 123.5], "box_mm": [77, 7.3, 266.8, 282.7]}
  ]
}
```
* `image`: a row of your sheet, rotated so the street runs up the page, at 1:250 (1 m = 4 mm).
* `x_range_m`: the stretch of street the image covers, on the same axis as the building positions (x increases up the page).
* `box_mm`: left, top, width, height of the image on the spread (mm).
* `line_h_units`: horizontal position of each side's building line on the spread, in metres at 1:250 (1 unit = 4 mm).
  `columns_h_units`: where each side's analysis columns start.
* With `rows`, the tool draws only the overlay (ground-floor tint, tags and columns) and no building band.
