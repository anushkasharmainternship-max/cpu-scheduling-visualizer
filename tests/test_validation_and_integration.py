"""Invalid-input handling for every module, plus integration tests that run
the whole application the way a user would."""
import json
import os
import subprocess
import sys

import pytest

from osim import analysis
from osim.validation import (ValidationError, bankers, disk, frames, int_list,
                             load_workload, partitions, quantum, reference_string)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


# ---- invalid input, every module ---------------------------------------------
@pytest.mark.parametrize("call", [
    lambda: quantum("0"),
    lambda: quantum("two"),
    lambda: frames("0"),
    lambda: frames("51"),
    lambda: reference_string(""),
    lambda: reference_string("1 2 -3"),
    lambda: partitions("100 0", "10"),
    lambda: partitions("100", ""),
    lambda: disk("10 300", "53", "200"),
    lambda: disk("10", "200", "200"),
    lambda: disk("10", "5", "1"),
    lambda: int_list(42, "x"),
])
def test_invalid_values_rejected(call):
    with pytest.raises(ValidationError):
        call()


def test_bankers_allocation_above_max_rejected():
    with pytest.raises(ValidationError, match="exceeds its max"):
        bankers({"available": [1], "max": [[1]], "allocation": [[2]]})


def test_bankers_wrong_row_length_rejected():
    with pytest.raises(ValidationError, match="must have 2 values"):
        bankers({"available": [1, 1], "max": [[1, 1]], "allocation": [[1]]})


def test_bankers_missing_key_rejected():
    with pytest.raises(ValidationError, match="missing"):
        bankers({"available": [1], "max": [[1]]})


def test_missing_file_and_bad_json(tmp_path):
    with pytest.raises(ValidationError, match="not found"):
        load_workload(str(tmp_path / "nope.json"))
    bad = tmp_path / "bad.json"
    bad.write_text("{ not json")
    with pytest.raises(ValidationError, match="not valid JSON"):
        load_workload(str(bad))


def test_workload_missing_section(tmp_path):
    p = tmp_path / "w.json"
    p.write_text(json.dumps({"cpu": {"processes": [{"pid": "A", "arrival": 0, "burst": 1}]}}))
    with pytest.raises(ValidationError, match="memory"):
        load_workload(str(p))


def test_shipped_invalid_workload_rejected():
    with pytest.raises(ValidationError):
        load_workload(os.path.join(DATA, "invalid_workload.json"))


# ---- integration: whole application ---------------------------------------------
@pytest.mark.parametrize("name", ["textbook.json", "server_load.json"])
def test_full_analysis_writes_all_evidence(tmp_path, name):
    summary, files = analysis.run_full(load_workload(os.path.join(DATA, name)), str(tmp_path), charts=True)
    assert set(summary) == {"dataset", "cpu", "memory", "deadlock", "disk"}
    assert len([k for k in files if k.startswith("trace_")]) == 4
    assert len([k for k in files if k.startswith("chart_")]) == 6
    for p in files.values():
        assert os.path.getsize(p) > 0


def test_server_dataset_shows_deadlock_and_belady(tmp_path):
    summary, _ = analysis.run_full(load_workload(os.path.join(DATA, "server_load.json")),
                                   str(tmp_path), charts=False)
    assert any("deadlock among" in o for o in summary["deadlock"])
    assert any("Belady" in o for o in summary["memory"])


def _run(*args, stdin=""):
    return subprocess.run([sys.executable, os.path.join(ROOT, "main.py"), *args],
                          input=stdin, capture_output=True, text=True, cwd=ROOT, timeout=120)


def test_cli_demo_valid_and_invalid():
    ok = _run("--demo", os.path.join("data", "textbook.json"), "--no-charts")
    assert ok.returncode == 0 and "Integrated analysis" in ok.stdout
    bad = _run("--demo", os.path.join("data", "invalid_workload.json"))
    assert bad.returncode == 1 and "Error:" in bad.stdout


def test_menu_survives_bad_choices_and_exits():
    r = _run(stdin="9\nhello\n4\n1\n0\n")
    assert r.returncode == 0
    assert "Enter one of" in r.stdout and "SSTF" in r.stdout and "Goodbye" in r.stdout


def test_menu_end_of_input_exits_cleanly():
    r = _run(stdin="1\n")
    assert r.returncode == 0 and "Traceback" not in r.stderr
