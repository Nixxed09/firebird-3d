"""Tests for tools/experiment.py helpers. Run: python -m pytest -q tools/test_experiment.py"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiment  # noqa: E402


def test_perm_p_separates_clear_and_noise():
    assert experiment.perm_p([1, 2, 3, 4], [11, 12, 13, 14]) < 0.1
    assert experiment.perm_p([1, 5, 3, 7], [2, 6, 4, 8]) > 0.3
    assert experiment.perm_p([1], [2, 3]) is None


def test_in_band():
    bands = {"regain_s": (3.0, 12.0), "stuck_share": (None, 0.1)}
    assert experiment.in_band("regain_s", 5, bands)
    assert not experiment.in_band("regain_s", 2, bands)
    assert experiment.in_band("stuck_share", 0.1, bands)
    assert experiment.in_band("anything", 99, bands)


def write(tmp_path, spec):
    p = tmp_path / "s.json"
    p.write_text(json.dumps(spec), encoding="utf-8")
    return p


BASE = {"name": "t", "question": "q", "map": "twin", "baseline": "a", "watch": ["seconds"],
        "variants": {"a": {}, "b": {"FB_TWIN_PORCH_X": "900"}}}


def test_spec_ok(tmp_path):
    assert experiment.load_spec(write(tmp_path, BASE))["name"] == "t"


@pytest.mark.parametrize("change", [
    {"variants": {"a": {}, "b": {"FB_TWIN_PORCH_TYPO": "1"}}},   # unknown dial
    {"baseline": "zzz"},                                         # baseline not a variant
    {"variants": {"a": {}}},                                     # only one variant
    {"map": "nowhere"},                                          # no builder
])
def test_spec_refused(tmp_path, change):
    with pytest.raises(SystemExit):
        experiment.load_spec(write(tmp_path, {**BASE, **change}))


def test_shipped_specs_load():
    for p in (Path(__file__).resolve().parent / "experiments").glob("*.json"):
        experiment.load_spec(p)


def test_audit_matrix_uses_real_maps_and_modes():
    import agent
    import fun_audit
    for mode, where, driver, skill, secs in fun_audit.MATRIX:
        assert where in agent.MAPS and mode in ("duel", "rush", "siege")
        assert driver in ("marksman", "brawler") and 1 <= skill <= 4 and 1 <= secs <= 900


def test_duel_only_bands_skip_other_modes():
    import fun_signals
    assert {"regain_s", "seconds"} <= fun_signals.DUEL_ONLY
    assert set(fun_signals.PLAIN) >= set(fun_signals.TARGETS)
