from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Iterable, Iterator, Mapping

from .validator import GeometryValidator
from .fixer import CoordinateFixer
from .reporter import ReportBuilder
from .visualizer import AsciiHeatmap


def read_csv(path: Path) -> Iterator[dict]:
    with path.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            yield row


def read_ndjson(path: Path) -> Iterator[dict]:
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def _json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_safe(item) for item in value]
    return value


def write_ndjson(path: Path, rows: Iterable[Mapping[str, object]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(_json_safe(row), allow_nan=False))
            handle.write("\n")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="GeoCleanr command line interface")
    parser.add_argument("--input", required=True, help="Path to CSV or newline-delimited JSON file")
    parser.add_argument("--format", choices=["csv", "ndjson"], default="csv")
    parser.add_argument("--report", help="Path to write Markdown report (defaults to stdout)")
    parser.add_argument("--write-fixed", help="Optional path to write cleaned records as NDJSON")
    parser.add_argument("--heatmap", action="store_true", help="Print ASCII heatmap after validation")
    parser.add_argument("--clip", action="store_true", help="Allow clipping to coordinate bounds")
    parser.add_argument("--swap-axes", action="store_true", help="Allow the axis-swap heuristic")
    parser.add_argument("--wrap-longitude", action="store_true", help="Allow wrapping 0?360 longitudes")
    parser.add_argument("--fallback", nargs=2, type=float, metavar=("LAT", "LON"), help="Explicit replacement coordinates")
    parser.add_argument("--audit", help="Audit NDJSON path; defaults to OUTPUT.audit.ndjson")
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    if args.format == "csv":
        records = list(read_csv(input_path))
    else:
        records = list(read_ndjson(input_path))

    validator = GeometryValidator()
    fixer = CoordinateFixer(clip=args.clip, swap_axes=args.swap_axes, wrap_longitude=args.wrap_longitude,
                            fallback=tuple(args.fallback) if args.fallback else None)
    builder = ReportBuilder()
    heatmap = AsciiHeatmap()

    issues = validator.validate(records)
    summary = builder.build_summary(issues)
    report_text = builder.to_markdown(summary)

    if args.report:
        Path(args.report).write_text(report_text, encoding="utf-8")
    else:
        print(report_text)

    if args.heatmap:
        visualization = heatmap.render(records)
        print("\nASCII heatmap:\n")
        print(visualization)

    if args.write_fixed:
        results = fixer.fix_all(records)
        write_ndjson(Path(args.write_fixed), (result.record for result in results))
        audit = ({"index": i, "fixes": result.fixes, "changes": result.changes,
                  "remaining_issues": [issue.message for issue in validator.validate([result.record])]}
                 for i, result in enumerate(results))
        write_ndjson(Path(args.audit or (args.write_fixed + ".audit.ndjson")), audit)


if __name__ == "__main__":  # pragma: no cover
    main()
