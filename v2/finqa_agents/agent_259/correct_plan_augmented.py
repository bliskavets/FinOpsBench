import argparse
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# We first attempt to import the *tool layer* that the agent itself will use.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_labels,
    list_metric_names_for_period,
    get_metric_value,
    calculate_percentage_change,
)

# We also import the DB generator so we can lazily build the DB if the caller
# forgot to do so before invoking this script (this happened during the last
# run and produced a KeyError).
try:
    from synthetic_db_generator_augmented import create_augmented_database
except ImportError:  # pragma: no cover – should never happen in the eval env
    create_augmented_database = None  # type: ignore


# ---------------------------------------------------------------------------
# Helper utilities (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _ensure_database_exists(db_path: str = "synthetic_finance.db") -> None:
    """If the synthetic DB is missing or appears empty, (re)generate it.

    The evaluation harness *should* call `synthetic_db_generator_augmented.py`
    before running this plan, yet we observed a failure in the previous step
    where the DB had not been created.  To make the pipeline resilient we
    proactively check for the DB and create it on-the-fly if necessary.
    """
    needs_regen = False

    if not Path(db_path).exists():
        needs_regen = True
    else:
        # Quick heuristic: if DB file exists but its size is < 1 KiB it is
        # almost certainly empty / corrupt → regenerate.
        if Path(db_path).stat().st_size < 1024:
            needs_regen = True

    if needs_regen:
        if create_augmented_database is None:
            raise RuntimeError("Database is missing and generator could not be imported.")
        create_augmented_database(db_path)


def _find_label_containing(keyword: str, labels):
    """Return the *first* period label that contains `keyword` (case-insensitive)."""
    keyword_lower = keyword.lower()
    for lbl in labels:
        if keyword_lower in lbl.lower():
            return lbl
    return None  # caller will handle "not found" gracefully


# ---------------------------------------------------------------------------
# Main logic – must rely *only* on the public tool layer for finance logic
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in Visa's effective price per share "
            "from December 2011 to July 2012 using ONLY the high-level tools."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # 0️⃣  Make sure the SQLite DB is physically present so that the tools work.
    db_path = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    _ensure_database_exists(db_path)

    # 1️⃣  Discover the available period labels.
    period_labels = list_period_labels()

    # 2️⃣  Identify the labels for the two required dates.  If they are not
    #     present, something is wrong with DB generation; raise a clear error.
    label_dec_2011 = _find_label_containing("december 2011", period_labels)
    label_jul_2012 = _find_label_containing("july 2012", period_labels)

    if label_dec_2011 is None or label_jul_2012 is None:
        raise RuntimeError(
            "Required period labels not found in DB even after regeneration. "
            f"Found labels: {period_labels}"
        )

    # 3️⃣  Confirm the metric we need is available for each period (adds a hop).
    metric_name = "effective_price_per_share"
    for lbl in (label_dec_2011, label_jul_2012):
        if metric_name not in list_metric_names_for_period(lbl):
            raise RuntimeError(f"Metric '{metric_name}' missing for period '{lbl}'.")

    # 4️⃣  Retrieve the metric values via the dedicated tool.
    price_dec_2011 = get_metric_value(label_dec_2011, metric_name)
    price_jul_2012 = get_metric_value(label_jul_2012, metric_name)

    if price_dec_2011 is None or price_jul_2012 is None:
        raise RuntimeError("Failed to obtain both metric values – cannot proceed.")

    # 5️⃣  Compute the desired percentage change through the calculator tool.
    answer = calculate_percentage_change(price_dec_2011, price_jul_2012, decimal_places=1)

    # 6️⃣  Persist answer for the auto-grader.
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()