# RestTO — bench data cleaning report

- Source file: `/Users/akhanaliamangeldi/restto/data/raw/benches.geojson`
- Source SHA-256: `df91c4a7cbaf6aa8866a3903db05d14700cc0bffaec39175ca6ec74ba4de0c61`
- Generated (UTC): 2026-12-05 03:31:39
- Source: [City of Toronto — Street Furniture - Bench](https://open.toronto.ca/dataset/street-furniture-bench/)

## Pipeline counts

| Step | Rows remaining | Notes |
|---|---:|---|
| 1. Raw features | 2,256 |  |
| 2. Extracted point locations | 2,256 |  |
| 3. Valid locations with source IDs | 2,256 | 0 rejected |
| 4. Toronto bounding-box warning | 2,256 | 0 flagged; 0 removed |
| 5. Preserve all status values | 2,256 | no status records removed |
| 6. Unique source and location IDs | 2,256 | conflicts fail the pipeline |
| 7. Flag nearby locations | 2,256 | 1 flagged; 0 removed |
| 8. Standardized columns | 2,256 |  |
| 9. Existing-only map subset | 2,042 | status == 'Existing' |

## Raw geometry types (source features)

- MultiPoint: 2,256

## Status distribution (all valid locations)

- Existing: 2,042
- Temporarily Removed: 214

## Asset types (all valid locations)

- Mini: 778
- Standard: 1,478

## Rejected locations (not exported to the map or analysis CSV)

- Total rejected: 0

## Choices and limitations

- Locations within 2 metres are **flagged, not deleted**. Nearby records may represent different real benches.
- Locations outside the approximate Toronto bounding box are **flagged, not deleted**. An authoritative city boundary may be used later.
- All valid bench statuses are retained in `benches.clean.csv`; only `Existing` records are exported to the website GeoJSON.
- Source IDs must be unique across raw features; conflicting IDs stop the pipeline for manual review.
- Records lacking IDs or valid point coordinates are written to `benches.rejected.csv` instead of being silently discarded.
- The source is not a complete inventory of public seating. A missing record does not prove a missing bench.
- The City's `Existing` status does not independently confirm that a bench is currently present or usable.

## Generated files

- `data/processed/benches.clean.csv`: full validated dataset
- `data/processed/benches.rejected.csv`: rejected locations and reasons
- `data/processed/benches.nearby.csv`: possible spatial duplicates for review
- `public/data/benches.active.geojson`: Existing-only features for RestTO
