import csv
import io
import json, sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from swarm import load_config, main, run_swarm, ARCHETYPES

CFG = Path(__file__).resolve().parents[1] / "examples" / "aegis.json"

def test_shares_sum_to_one():
    assert abs(sum(a[1] for a in ARCHETYPES) - 1.0) < 1e-9

def test_deterministic_and_funnel_sums():
    cfg = load_config(CFG)
    a, b = run_swarm(cfg, 300, 42), run_swarm(cfg, 300, 42)
    assert a == b
    assert sum(a["final"].values()) == 300
    assert 0 <= a["paying_pct"] <= 100

def test_free_converts_at_least_as_much_as_paid():
    cfg = load_config(CFG)
    free = run_swarm(dict(cfg, price_monthly=0), 300, 7)
    paid = run_swarm(dict(cfg, price_monthly=19), 300, 7)
    assert free["paying_pct"] >= paid["paying_pct"]

def test_stronger_proof_helps():
    cfg = load_config(CFG)
    weak = run_swarm(dict(cfg, proof=1), 500, 7)
    strong = run_swarm(dict(cfg, proof=10), 500, 7)
    assert strong["trial_or_paying_pct"] >= weak["trial_or_paying_pct"]


def assert_csv_reports(out, result):
    with (out / "swarm-funnel.csv").open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == ["stage", "simulated_agents", "note"]
        funnel = list(reader)
    with (out / "swarm-segments.csv").open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == ["segment", "simulated_agents",
                                     "simulated_trial_or_paying", "simulated_paying_state", "note"]
        segments = list(reader)
    assert [r["stage"] for r in funnel] == ["unaware", "aware", "interested", "trial", "paying", "passed"]
    assert {r["stage"]: int(r["simulated_agents"]) for r in funnel} == result["final"]
    assert [r["segment"] for r in segments] == sorted(result["by_segment"])
    assert {r["segment"]: {"agents": int(r["simulated_agents"]),
                           "trial_or_paying": int(r["simulated_trial_or_paying"]),
                           "paying": int(r["simulated_paying_state"])}
            for r in segments} == result["by_segment"]
    assert sum(int(r["simulated_agents"]) for r in funnel) == result["agents"]
    assert sum(int(r["simulated_agents"]) for r in segments) == result["agents"]
    for row in funnel + segments:
        assert row["note"] == (result["note"] +
                               " At zero price, paying is a free-tier state, not payment.")


def test_csv_opt_in_and_default_reports_unchanged():
    with TemporaryDirectory() as tmp:
        default, exported = Path(tmp) / "default", Path(tmp) / "csv"
        args = ["--config", str(CFG), "--agents", "100", "--seed", "42", "--prices", "0,19"]
        with redirect_stdout(io.StringIO()):
            assert main(args + ["--out-dir", str(default)]) == 0
            assert main(args + ["--out-dir", str(exported), "--csv"]) == 0
        reports = {"swarm-results.json", "swarm-results.md"}
        csvs = {"swarm-funnel.csv", "swarm-segments.csv"}
        assert {p.name for p in default.iterdir()} == reports
        assert {p.name for p in exported.iterdir()} == reports | csvs
        for name in reports:
            assert (default / name).read_bytes() == (exported / name).read_bytes()
        data = json.loads((exported / "swarm-results.json").read_text(encoding="utf-8"))
        assert len(data["price_sweep"]) == 2
        assert_csv_reports(exported, data["main"])
        before = {name: (exported / name).read_bytes() for name in csvs}
        with redirect_stdout(io.StringIO()):
            assert main(args + ["--out-dir", str(exported), "--csv"]) == 0
        assert {name: (exported / name).read_bytes() for name in csvs} == before


def test_csv_zero_price_and_no_config_text():
    cfg = dict(load_config(CFG), price_monthly=0, name="=SYNTHETIC_PRODUCT",
               assumptions=["SYNTHETIC_ASSUMPTION"], real_evidence=["SYNTHETIC_EVIDENCE"])
    with TemporaryDirectory() as tmp:
        config = Path(tmp) / "config.json"
        config.write_text(json.dumps(cfg), encoding="utf-8")
        out = Path(tmp) / "out"
        with redirect_stdout(io.StringIO()):
            assert main(["--config", str(config), "--agents", "300", "--seed", "7",
                         "--out-dir", str(out), "--csv"]) == 0
        result = json.loads((out / "swarm-results.json").read_text(encoding="utf-8"))["main"]
        assert result["price_monthly"] == 0
        assert result["final"]["paying"] > 0
        assert result["simulated_mrr_per_1000_reached"] == 0
        assert_csv_reports(out, result)
        for name in ("swarm-funnel.csv", "swarm-segments.csv"):
            assert "SYNTHETIC_" not in (out / name).read_text(encoding="utf-8")


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
    print("all tests passed")
