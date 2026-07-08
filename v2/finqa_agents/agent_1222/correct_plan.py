import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Patch the buggy _get_connection helper from tools.py at **runtime** so that
# all the higher-level helper functions it exposes work correctly.
# ---------------------------------------------------------------------------
import tools  # noqa: E402 – import after stdlib extras is fine here


def _fixed_get_connection(db_path: str = tools.DB_FILE):  # type: ignore
    """Return a *read-only* SQLite connection using a properly built URI.

    The original implementation in tools._get_connection erroneously built an
    URI of the form ``file:file:///abs/path?...`` which SQLite cannot open.
    This replacement builds the correct URI: ``file:/abs/path?mode=ro``.
    """

    abs_path = str(Path(db_path).resolve())  # e.g. "/home/user/synthetic_finance.db"
    # Read-only URI requires *one* "file:" prefix followed by absolute path
    return sqlite3.connect(f"file:{abs_path}?mode=ro", uri=True)


# Monkey-patch the original helper so that *all* tools.* functions that rely on
# it (list_acquisitions_in_year, get_total_price_million, …) now operate with
# the fixed implementation.
tools._get_connection = _fixed_get_connection  # type: ignore[attr-defined]

# Bring the high-level tool functions into local namespace for convenience
from tools import (  # noqa: E402 – after monkey-patch is intentional
    list_acquisitions_in_year,
    get_total_price_million,
    get_in_service_allocation_million,
)

# ---------------------------------------------------------------------------
# Helper functions specific to this plan
# ---------------------------------------------------------------------------

def pick_december_2007_acquisition() -> int:
    """Return the acquisition *id* for the December 2007 purchase.

    The synthetic DB may contain several 2007 acquisitions.  We identify the
    required one by checking that the month component of the ISO date is "12".
    """
    acqs_2007 = list_acquisitions_in_year(2007)
    dec_acqs = [a for a in acqs_2007 if "-12-" in a["purchase_date"]]
    if not dec_acqs:
        raise RuntimeError("No December 2007 acquisition found in DB.")
    return dec_acqs[0]["id"]


def compute_in_service_percentage(acq_id: int) -> float:
    total_price = get_total_price_million(acq_id)
    in_service = get_in_service_allocation_million(acq_id)
    return (in_service / total_price) * 100.0


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Calculate the percentage of assets allocated to in-service real estate (Dec 2007 acquisition)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    acq_id = pick_december_2007_acquisition()
    percent = compute_in_service_percentage(acq_id)

    answer = f"{round(percent, 1)}%"  # Expected format: e.g. "71.5%"

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
