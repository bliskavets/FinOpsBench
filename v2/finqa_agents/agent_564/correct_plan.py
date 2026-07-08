import argparse
import math
from pathlib import Path

# ---------------------------------------------------------------------------
# Patch the tools module so it can locate the SQLite DB irrespective of the
# current working-directory.  The original implementation expected the DB to
# live inside a *subfolder* next to tools.py (``tools/synthetic_finance.db``),
# but the DB is actually generated in the *project root* as
# ``synthetic_finance.db``.  We therefore monkey-patch the private `_DB_PATH`
# before any data-fetching functions are invoked.
# ---------------------------------------------------------------------------
import importlib
_tools = importlib.import_module("tools")  # runtime import so we can patch
_tools._DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

from tools import get_interest_penalties_accrual  # noqa: E402  (after patch)

# ---------------------------------------------------------------------------
# Helper – percentage increase with *truncation* (not banker's rounding)
# ---------------------------------------------------------------------------

def pct_increase_truncated(new: float, old: float) -> float:
    """Return the percentage increase truncated to 2-dp (matches disclosure)."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage increase.")
    raw_pct = (new - old) / old * 100  # e.g., 30.666…
    return math.trunc(raw_pct * 100) / 100.0  # → 30.66


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(
        description="Compute % increase in accrued balance for interest & penalties (2015→2016)"
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # 1️⃣  Fetch the two balances via the provided tool (one DB hop per year)
    bal_2016 = get_interest_penalties_accrual(2016)
    bal_2015 = get_interest_penalties_accrual(2015)

    # 2️⃣  Calculate the truncated percentage increase
    increase_pct = pct_increase_truncated(bal_2016, bal_2015)

    answer = f"{increase_pct}%"  # final answer must include the '%' sign

    # 3️⃣  Persist the result so the evaluation harness can read it
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
