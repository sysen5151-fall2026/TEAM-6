"""Participation summary, small-group suppression, retirement export and pilot measures.

Requirements: 2.2.1 (enrollment count, weekly active count, total CO2e for a reporting period), 2.2.2 (no individual data),
2.2.3 (suppress any aggregate group of fewer than 5 Commuters; 5 is a proposed default the sponsor must confirm),
2.3.4 (pilot results per measure of effectiveness), 2.3.7 (export the approved aggregates at retirement).
Only counts and totals leave this module: no user name, no trip and no place.
"""
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.model_trace import realizes

MIN_GROUP = 5  # proposed default (requirement 2.2.3); the pilot sponsor must confirm it
SUPPRESSED = "suppressed: fewer than %d Commuters"


def suppress_small_groups(groups: dict, min_size: int = MIN_GROUP) -> dict:
    """groups: label -> number of Commuters in that group. A group below min_size is reported as None (suppressed)."""
    return {label: (n if n >= min_size else None) for label, n in groups.items()}


def _day(value) -> str:
    return value if isinstance(value, str) else value.isoformat()


@realizes("UC.2")
def participation_summary(db, start, end, min_group: int = MIN_GROUP) -> dict:
    """Enrollment count, weekly active count and total CO2e for the reporting period start..end (inclusive, ISO dates).

    Demo accounts are not counted. A figure whose group has fewer than `min_group` Commuters is None and says so in `notes`.
    Weekly active = Commuters with at least one confirmed trip dated in the last 7 days of the period.
    """
    start, end = _day(start), _day(end)
    end_epoch = int((datetime.fromisoformat(end).replace(tzinfo=timezone.utc) + timedelta(days=1)).timestamp())
    enrolled = db.execute("SELECT COUNT(*) FROM users WHERE is_demo = 0 AND created_at < ?", (end_epoch,)).fetchone()[0]
    week_start = (date.fromisoformat(end) - timedelta(days=6)).isoformat()
    active = db.execute("SELECT COUNT(DISTINCT t.user_id) FROM trips t JOIN users u ON u.id = t.user_id "
                        "WHERE u.is_demo = 0 AND t.date BETWEEN ? AND ?", (week_start, end)).fetchone()[0]
    contributors, total_g = db.execute("SELECT COUNT(DISTINCT t.user_id), COALESCE(SUM(t.co2e_g), 0) FROM trips t JOIN users u ON u.id = t.user_id "
                                       "WHERE u.is_demo = 0 AND t.date BETWEEN ? AND ?", (start, end)).fetchone()
    weeks = {}
    day = date.fromisoformat(start)
    while day <= date.fromisoformat(end):
        stop = min(day + timedelta(days=6), date.fromisoformat(end))
        n = db.execute("SELECT COUNT(DISTINCT t.user_id) FROM trips t JOIN users u ON u.id = t.user_id WHERE u.is_demo = 0 AND t.date BETWEEN ? AND ?",
                       (day.isoformat(), stop.isoformat())).fetchone()[0]
        weeks[day.isoformat()] = n
        day = stop + timedelta(days=1)
    groups = suppress_small_groups({"enrollment": enrolled, "weekly_active": active, "co2e_contributors": contributors}, min_group)
    notes = [(SUPPRESSED % min_group) + ": " + k for k, v in groups.items() if v is None]
    return {
        "period": {"start": start, "end": end},
        "enrollment_count": groups["enrollment"],
        "weekly_active_count": groups["weekly_active"],
        "total_co2e_g": round(total_g, 1) if groups["co2e_contributors"] is not None else None,
        "weekly_active_by_week": suppress_small_groups(weeks, min_group),
        "min_group": min_group,
        "notes": notes,
    }


@realizes("OP.4")
def export_approved_aggregates(summary: dict, path) -> Path:
    """Write the approved (not suppressed) aggregates to a JSON file at service retirement. No personal data is in a summary."""
    approved = {k: v for k, v in summary.items() if k not in ("notes",)}
    approved["weekly_active_by_week"] = {w: n for w, n in summary["weekly_active_by_week"].items() if n is not None}
    approved["suppressed_figures"] = list(summary["notes"])
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(approved, indent=2), encoding="utf-8")
    return path


@realizes("OP.3")
def pilot_measures(db, start, end) -> list:
    """The stakeholder measures of effectiveness with a pilot result where the product can measure one, and 'not measured' otherwise.

    Each row: (requirement, measure, result or None, how it is measured). The pilot has not run: this lists what a pilot report
    will contain and gives the three figures the product already computes.
    """
    s = participation_summary(db, start, end)
    return [
        ("2.2.1", "Enrollment count", s["enrollment_count"], "accounts created before the end of the period (demo accounts excluded)"),
        ("2.2.1", "Weekly active count", s["weekly_active_count"], "accounts with a confirmed trip in the last 7 days"),
        ("2.2.1", "Total CO2e of confirmed trips (g)", s["total_co2e_g"], "sum over confirmed trips dated in the period"),
        ("2.1.1", "Share of timed entry tasks done in 30 s", None, "not measured: needs a pilot session with people"),
        ("2.1.10", "Explanations that state only calculated facts", None, "not measured: 50-explanation inspection"),
        ("2.1.18", "Place suggestions that match what was typed", None, "not measured: needs the 90 percent measurement"),
        ("2.2.4", "Monthly availability", None, "measured by src/service_check.py during the pilot"),
    ]
