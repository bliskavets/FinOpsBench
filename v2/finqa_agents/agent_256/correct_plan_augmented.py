import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# IMPORTANT ― make sure the *augmented* SQLite database exists **before** we
#             import any tool functions that rely on it.  The evaluation
#             harness may invoke this script without having executed
#             `synthetic_db_generator_augmented.py` first.  If the DB sitting
#             on disk is the *old* (non-augmented) version, the alias
#             resolution would fail (as we observed in the traceback).
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import generate_db as _generate_augmented_db

_DB_FILE = Path("synthetic_finance.db")

# Always (re)build the augmented DB – the generator is idempotent because it
# drops & recreates every table.  This guarantees that the schema contains the
# alias we need ("cg_distributions").
_generate_augmented_db(_DB_FILE)

# Now that the DB is in the right state we can safely import the tool layer.
from tools_augmented import (
    resolve_alias_to_canonical,
    get_metric_dollar_change,
    get_metric_half_percent_change,
)

# ---------------------------------------------------------------------------
# Parameters for the task at hand
# ---------------------------------------------------------------------------
ALIAS_USED_BY_REPORT = "cg_distributions"  # deliberately start from an alias
YEAR_FROM = 2007
YEAR_TO = 2008


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_percent_change() -> str:
    """Return the percentage change (e.g. "-33%") for the target metric.

    Steps:
      1. Resolve the alias ``cg_distributions`` → canonical metric name.
      2. Obtain the *signed* dollar change between the two years.
      3. Obtain the *half* of the absolute % change (always positive).
      4. Restore the algebraic sign and *double* the half-percent to get the
         full percentage change.
      5. Pretty-print as an integer percentage when applicable.
    """
    canonical_name = resolve_alias_to_canonical(ALIAS_USED_BY_REPORT)

    dollar_change = get_metric_dollar_change(canonical_name, YEAR_FROM, YEAR_TO)
    half_percent = get_metric_half_percent_change(canonical_name, YEAR_FROM, YEAR_TO)

    sign = -1 if dollar_change < 0 else 1
    full_percent = sign * 2 * half_percent

    return f"{int(full_percent)}%" if full_percent.is_integer() else f"{full_percent:.1f}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the requested percentage change and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    answer = compute_percent_change()
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
