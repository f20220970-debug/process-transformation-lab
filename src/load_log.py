"""Parse the XES event log into SQLite.

XES is an XML event-log format: a <log> of <trace> elements (cases), each
holding <event> elements with typed key/value children.  Nothing here needs a
process-mining library -- the parse is thirty lines of ElementTree, and doing it
directly means the schema is ours rather than a framework's.

Two tables come out:

    process_case   one row per case, with its planned and actual end dates
    process_event  one row per event, with its step number inside the case

The step number is assigned on load, ordered by timestamp, so SQL can compare
an event to the one before it without a correlated subquery.
"""
from __future__ import annotations

import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "receipt.xes"
DB = ROOT / "data" / "process.db"

SCHEMA = """
DROP TABLE IF EXISTS process_event;
DROP TABLE IF EXISTS process_case;

CREATE TABLE process_case (
    case_id        TEXT PRIMARY KEY,
    channel        TEXT,
    department     TEXT,
    responsible    TEXT,
    start_date     TEXT,
    planned_end    TEXT,
    actual_end     TEXT,
    deadline       TEXT
);

CREATE TABLE process_event (
    case_id     TEXT    NOT NULL REFERENCES process_case(case_id),
    step        INTEGER NOT NULL,          -- 1-based position within the case
    activity    TEXT    NOT NULL,
    resource    TEXT,
    work_group  TEXT,
    ts          TEXT    NOT NULL,
    PRIMARY KEY (case_id, step)
);

CREATE INDEX idx_ev_activity ON process_event(activity);
CREATE INDEX idx_ev_group    ON process_event(work_group);
CREATE INDEX idx_ev_ts       ON process_event(ts);
"""


def _attrs(node) -> dict:
    """Flatten an XES element's immediate typed children into a dict."""
    return {c.get("key"): c.get("value") for c in node
            if c.tag != "event" and c.get("key") is not None}


def _iso(value: str | None) -> str | None:
    """Normalise an XES timestamp to a sortable ISO string.

    SQLite compares TEXT lexicographically, so the offset has to go or
    '2011-01-01T00:00+02:00' sorts after '2011-01-01T01:00+01:00'.  Converting
    to UTC first keeps ordering and duration arithmetic honest.
    """
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return value
    if dt.tzinfo is not None:
        dt = dt.astimezone(tz=None).replace(tzinfo=None)
    return dt.isoformat(sep=" ", timespec="seconds")


def parse(path: Path = RAW):
    root = ET.parse(path).getroot()
    cases, events = [], []
    for trace in root.findall("trace"):
        ca = _attrs(trace)
        case_id = ca.get("concept:name")
        if case_id is None:
            continue
        cases.append((
            case_id, ca.get("channel"), ca.get("department"),
            ca.get("responsible"), _iso(ca.get("startdate")),
            _iso(ca.get("enddate_planned")), _iso(ca.get("enddate")),
            _iso(ca.get("deadline")),
        ))
        rows = []
        for ev in trace.findall("event"):
            ea = _attrs(ev)
            rows.append((ea.get("concept:name"), ea.get("org:resource"),
                         ea.get("org:group"), _iso(ea.get("time:timestamp"))))
        # Order by timestamp, then assign the step number.  The file is already
        # in order, but relying on file order would be a silent assumption.
        rows.sort(key=lambda r: r[3] or "")
        for i, (act, res, grp, ts) in enumerate(rows, start=1):
            events.append((case_id, i, act, res, grp, ts))
    return cases, events


def build(path: Path = RAW, db_path: Path = DB) -> Path:
    cases, events = parse(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO process_case VALUES (?,?,?,?,?,?,?,?)", cases)
    con.executemany("INSERT INTO process_event VALUES (?,?,?,?,?,?)", events)
    con.commit()
    print(f"built {db_path.name}: {len(cases):,} cases, {len(events):,} events")
    con.close()
    return db_path


if __name__ == "__main__":
    build()
