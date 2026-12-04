import json
from src.cli import demo, fmt


def test_demo_runs_end_to_end_and_all_invariants_pass(capsys):
    assert demo(bench=True, fuzz_cases=25) == 0
    out = capsys.readouterr().out
    assert "invariants PASS" in out and "Bootstrapped curve" in out and "Benchmark" in out


def test_demo_without_benchmark(capsys):
    assert demo(bench=False, fuzz_cases=10) == 0
    assert "Benchmark" not in capsys.readouterr().out


def test_fmt():
    assert fmt(1234.5678, 2) == "1,234.57"
