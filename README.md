# GeoCleanr

A small educational Python package for checking latitude and longitude columns in CSV or NDJSON files. It reports missing, non-numeric and out-of-range values, converts common coordinate strings, and can write an ASCII overview of point density.

## Install and try it

Use Python 3.11 or later.

```sh
pip install -e ".[dev]"
geocleanr --input sample.csv --report report.md --write-fixed fixed.ndjson
python -m pytest -q
```

CSV input uses `lat` and `lon` columns. NDJSON is also supported with `--format ndjson`. The Python API accepts custom field names.

## What gets changed

By default, the fixer converts numeric strings but does not invent replacement locations, swap axes, wrap longitudes or clip out-of-range values. Missing and unusable values remain unresolved. Check the validation report before using the exported coordinates.

If you know the source convention, you can explicitly enable `--swap-axes`, `--wrap-longitude` or `--clip`. `--fallback LAT LON` supplies a replacement pair. These options are heuristics, not recovery of the original location. They can produce incorrect coordinates even when the result falls inside valid bounds.

Every `--write-fixed` export also writes `OUTPUT.audit.ndjson`, listing changes and remaining issues by record index. Use `--audit PATH` to choose another location.

```python
from geocleanr import CoordinateFixer, GeometryValidator

rows = [{"lat": "45.5", "lon": "9.2"}, {"lat": None, "lon": 10}]
results = CoordinateFixer().fix_all(rows)
issues = GeometryValidator().validate(result.record for result in results)
```

Version 0.2 changes the defaults. Earlier examples using automatic fallback or clipping must opt into those behaviours explicitly.

## Scope

This package checks coordinate pairs. It does not repair polygon geometry, infer a CRS, reproject a dataset or verify that a point belongs to the intended study area. A coordinate within global bounds can still be wrong.

The repository includes tests and examples. MIT licence.
