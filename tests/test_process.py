"""Tests for the log parse and the process analyses.

The failure mode for this kind of analysis is not a crash: it is a query that
returns a plausible table built on a wrong join or a dropped row. These check
invariants that must hold if each query means what it says.
"""
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import load_log  # noqa: E402
import run_sql   # noqa: E402

DB = ROOT / "data" / "process.db"
pytestmark = pytest.mark.skipif(
    not DB.exists(), reason="process.db missing -- run src/load_log.py")


@pytest.fixture(scope="module")
def con():
    c = sqlite3.connect(DB)
    yield c
    c.close()


@pytest.fixture(scope="module")
def results():
    return run_sql.run_all(quiet=True)


# --- the parse ---------------------------------------------------------------

def test_every_event_belongs_to_a_known_case(con):
    orphans = con.execute("""
        SELECT COUNT(*) FROM process_event e
        LEFT JOIN process_case c ON c.case_id = e.case_id
        WHERE c.case_id IS NULL
    """).fetchone()[0]
    assert orphans == 0


def test_every_case_has_at_least_one_event(con):
    empty = con.execute("""
        SELECT COUNT(*) FROM process_case c
        WHERE NOT EXISTS (SELECT 1 FROM process_event e WHERE e.case_id = c.case_id)
    """).fetchone()[0]
    assert empty == 0


def test_steps_are_a_dense_sequence_from_one(con):
    """A gap or a repeat in step numbering would corrupt every LAG/LEAD query."""
    bad = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT case_id, MIN(step) mn, MAX(step) mx, COUNT(*) n
            FROM process_event GROUP BY case_id
            HAVING mn <> 1 OR mx <> n)
    """).fetchone()[0]
    assert bad == 0


def test_steps_are_ordered_by_timestamp(con):
    """load_log sorts before numbering; this proves it rather than assuming it."""
    out_of_order = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT ts, LAG(ts) OVER (PARTITION BY case_id ORDER BY step) prev
            FROM process_event)
        WHERE prev IS NOT NULL AND ts < prev
    """).fetchone()[0]
    assert out_of_order == 0


def test_timestamps_are_sortable_text(con):
    """SQLite compares TEXT lexicographically, so a stray offset breaks ordering."""
    row = con.execute("SELECT ts FROM process_event LIMIT 1").fetchone()[0]
    assert len(row) == 19 and row[4] == "-" and row[10] == " "
    assert "+" not in row and "Z" not in row


def test_iso_normaliser_strips_offsets():
    assert load_log._iso("2011-10-01T19:45:13+02:00").endswith(":13")
    assert "+" not in load_log._iso("2011-10-01T19:45:13+02:00")
    assert load_log._iso(None) is None


# --- the analyses ------------------------------------------------------------

def test_data_quality_counts_reconcile(results):
    q = results["00_data_quality"].iloc[0]
    assert q["cases"] == 1434
    # Usable = closed, minus the ones that end before they start.
    assert q["usable_for_cycle_time"] == (
        q["cases"] - q["still_open"] - q["ends_before_start"])


def test_variant_shares_are_cumulative_and_bounded(results):
    df = results["02_variants"]
    assert df["cumulative_pct"].is_monotonic_increasing
    assert df["cumulative_pct"].max() <= 100.01
    assert df["pct_of_cases"].iloc[0] == df["cumulative_pct"].iloc[0]


def test_rework_only_lists_activities_that_actually_repeat(results):
    df = results["03_rework"]
    assert (df["wasted_executions"] > 0).all()
    assert (df["total_executions"] >= df["cases_touching"]).all()
    assert (df["worst_case_repeats"] >= 2).all()


def test_handoffs_never_record_a_group_handing_to_itself(results):
    df = results["04_handoffs"]
    assert (df["from_group"] != df["to_group"]).all()


def test_waiting_times_are_never_negative(results):
    """Negative waits would mean the step ordering is wrong."""
    assert (results["05_bottlenecks"]["mean_wait_days"] >= 0).all()
    assert (results["04_handoffs"]["mean_wait_hours"] >= 0).all()


def test_sla_breach_counts_do_not_exceed_case_counts(results):
    df = results["06_sla"]
    assert (df["breached"] <= df["cases"]).all()
    assert (df["breach_rate_pct"] <= 100).all()


def test_step_bands_cover_every_timed_case(results):
    bands = results["07_steps_vs_outcome"]
    usable = results["00_data_quality"].iloc[0]["usable_for_cycle_time"]
    assert bands["cases"].sum() == usable
    assert abs(bands["pct_of_cases"].sum() - 100) < 0.05


def test_automation_screen_only_keeps_high_volume_steps(results):
    assert (results["08_automation_candidates"]["executions"] >= 50).all()


def test_cycle_time_windows_sum_to_the_cycle(results):
    """The decomposition is only meaningful if the three parts add up."""
    for _, r in results["09_cycle_time_decomposition"].iterrows():
        total = r["mean_intake_days"] + r["mean_worked_days"] + r["mean_closure_days"]
        assert abs(total - r["mean_cycle_days"]) < 0.15, r["scope"]


def test_the_headline_holds_the_worked_window_is_the_smallest(results):
    """If this ever fails, the memo's recommendation is wrong and must change."""
    for _, r in results["09_cycle_time_decomposition"].iterrows():
        assert r["mean_worked_days"] < r["mean_intake_days"], r["scope"]
        assert r["mean_worked_days"] < r["mean_closure_days"], r["scope"]


def test_logged_workflow_is_a_minority_of_elapsed_time(results):
    allc = results["09_cycle_time_decomposition"].iloc[0]
    assert allc["scope"] == "all channels"
    assert allc["pct_worked"] < 20
