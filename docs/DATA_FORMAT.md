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
  "key_map_image": null,
  "site_plan_image": null,
  "photos": [{"path": "photo1.jpg", "caption": "North side, corner end"}],
  "out_dir": "out"
}
```
* 1 to 4 sides (the layouts are tuned for two).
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
