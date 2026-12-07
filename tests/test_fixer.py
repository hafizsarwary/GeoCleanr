from geocleanr.fixer import CoordinateFixer


def test_coordinate_fixer_swaps_axes_and_clips():
    # Lat is too large, so it will be clipped to 90.
    fixer = CoordinateFixer(clip=True, swap_axes=True, wrap_longitude=True)
    result = fixer.fix_record({"lat": 200, "lon": 45})

    assert result.record["lat"] == 90
    assert "lat_clipped" in result.fixes

    # Values also look swapped, so lat/lon are flipped.
    swapped = fixer.fix_record({"lat": 100, "lon": 25})
    assert swapped.record["lat"] == 25
    assert "swapped_axes" in swapped.fixes


def test_coordinate_fixer_handles_missing_values():
    # Both values missing: use the fallback pair.
    fixer = CoordinateFixer(fallback=(1.0, 2.0))

    result = fixer.fix_record({"lat": None, "lon": None})

    assert result.record["lat"] == 1.0
    assert "filled_missing" in result.fixes


def test_coordinate_fixer_fills_only_missing_side():
    # Only one side is missing: keep the good value, fill the empty one.
    fixer = CoordinateFixer(fallback=(9.0, 8.0))
    result = fixer.fix_record({"lat": None, "lon": 50})

    assert result.record["lat"] == 9.0
    assert result.record["lon"] == 50
    assert "lat_filled" in result.fixes


def test_coordinate_fixer_coerces_strings_and_wraps_longitude():
    # Trim whitespace, accept comma decimals, wrap 350 to -10.
    fixer = CoordinateFixer(clip=True, swap_axes=True, wrap_longitude=True)
    result = fixer.fix_record({"lat": " 12,5 ", "lon": 350})

    assert result.record["lat"] == 12.5
    assert result.record["lon"] == -10
    assert "coerced_from_string" in result.fixes
    assert "lon_wrapped" in result.fixes


def test_coordinate_fixer_outlier_guard_and_swap():
    # Swap when lat is in longitude-like range; drop extreme outlier.
    fixer = CoordinateFixer(max_abs=500, fallback=(1.0, 2.0), swap_axes=True)
    result = fixer.fix_record({"lat": 120, "lon": 40})
    assert result.record["lat"] == 40
    assert "swapped_axes" in result.fixes

    outlier = fixer.fix_record({"lat": 1000, "lon": 10})
    assert outlier.record["lat"] == 1.0
    assert "lat_outlier" in outlier.fixes


def test_defaults_do_not_invent_coordinates():
    fixer = CoordinateFixer()
    assert fixer.fix_record({"lat": None, "lon": 12}).record == {"lat": None, "lon": 12.0}
    assert fixer.fix_record({"lat": 200, "lon": 45}).record["lat"] == 200
    assert fixer.fix_record({"lat": 120, "lon": 25}).record["lat"] == 120
    assert fixer.fix_record({"lat": 12, "lon": 350}).record["lon"] == 350


def test_non_finite_coordinates_remain_unresolved():
    fixer = CoordinateFixer()
    for value in [float("nan"), float("inf"), "NaN"]:
        result = fixer.fix_record({"lat": value, "lon": 12})
        assert result.record["lat"] is None
        assert not fixer.validator.is_valid([result.record])


def test_cli_exports_audit_trail(tmp_path):
    import json
    from geocleanr.cli import main
    source = tmp_path / "input.csv"
    source.write_text("lat,lon\n,12\n200,45\n")
    output = tmp_path / "fixed.ndjson"
    main(["--input", str(source), "--write-fixed", str(output)])
    records = [json.loads(line) for line in output.read_text().splitlines()]
    audit = [json.loads(line) for line in (tmp_path / "fixed.ndjson.audit.ndjson").read_text().splitlines()]
    assert records[0]["lat"] is None and records[1]["lat"] == 200
    assert all(row["remaining_issues"] for row in audit)
