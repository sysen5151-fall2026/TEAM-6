"""Availability check (requirement 2.2.4): ask the running service for its log-in page once a minute and keep the answers.

    python -m src.service_check http://127.0.0.1:5000 --minutes 60 --out data/availability.csv

Availability of a period = successful checks / all checks (a check is successful when the page answers 200 within the timeout).
The 99.5 percent target is judged over a calendar month of the pilot; the pilot has not run, so only the tool exists.
"""
import argparse
import csv
import time
import urllib.request
from datetime import datetime

from src.model_trace import realizes


@realizes("OP.2")
def check(url: str, timeout: float = 5.0) -> tuple:
    """One check: (ok, seconds)."""
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/login", timeout=timeout) as response:
            ok = response.status == 200
    except OSError:
        ok = False
    return ok, round(time.perf_counter() - started, 3)


def availability(results) -> float:
    """Share of successful checks as a percentage. No checks is an error: 100 percent of nothing would hide a gap."""
    results = list(results)
    if not results:
        raise ValueError("no checks were made")
    return round(100.0 * sum(1 for ok in results if ok) / len(results), 3)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url")
    parser.add_argument("--minutes", type=float, default=1.0)
    parser.add_argument("--every", type=float, default=60.0, help="seconds between checks")
    parser.add_argument("--out", default="data/availability.csv")
    args = parser.parse_args(argv)
    end = time.time() + args.minutes * 60
    oks = []
    with open(args.out, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        while True:
            ok, seconds = check(args.url)
            oks.append(ok)
            writer.writerow([datetime.now().isoformat(timespec="seconds"), int(ok), seconds])
            f.flush()
            if time.time() >= end:
                break
            time.sleep(args.every)
    print(f"{len(oks)} checks, availability {availability(oks)} percent")


if __name__ == "__main__":
    main()
