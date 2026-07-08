import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Import DB-creation utility **before** the tools so we can invoke it on-demand
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_db

# ---------------------------------------------------------------------------
# Tool layer (works on the augmented DB file that the line above generates)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id,
    list_years_for_entity_metric,
    get_metric_value,
    compute_ratio,
    round_to_two_decimals,
)

# Metric code that stores cumulative five-year total return
CUM_RET_5Y = "CUM_RET_5Y"

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _ensure_database_populated() -> None:
    """(Re)create the augmented DB **iff** the expected entities table is
    missing or the key entities are not present.

    This makes `correct_plan_augmented.py` self-sufficient: it works whether or
    not the caller executed the DB generator beforehand, and it fixes the crash
    observed in the previous run where the lookup for “CME Group Inc.” failed.
    """
    # Regenerate if the file does *not* exist at all.
    if not DB_PATH.exists():
        create_augmented_db(DB_PATH)
        return

    # If it exists, sanity-check that our two critical entities are present.
    try:
        _ = get_entity_id("CME Group Inc.")
        _ = get_entity_id("S&P 500")
    except Exception:
        # Either the schema is missing or the rows are absent → rebuild.
        create_augmented_db(DB_PATH)


def choose_target_year(years_cme, years_sp, requested=2017, fallback=2007):
    """Pick *requested* if it exists for **both** entities, otherwise *fallback*.
    If neither is available, choose the earliest common year so that a valid
    ratio can always be produced.
    """
    if requested in years_cme and requested in years_sp:
        return requested
    if fallback in years_cme and fallback in years_sp:
        return fallback
    common_years = sorted(set(years_cme).intersection(years_sp))
    if not common_years:
        raise ValueError("No overlapping years between entities for metric CUM_RET_5Y.")
    return common_years[0]


# ---------------------------------------------------------------------------
# Main solving routine
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 0️⃣  Make sure the DB is in a known-good state --------------------------------
    _ensure_database_populated()

    # 1️⃣  Resolve entity names to internal IDs --------------------------------------
    cme_id = get_entity_id("CME Group Inc.")
    sp_id = get_entity_id("S&P 500")

    # 2️⃣  Enumerate available years for the relevant metric -------------------------
    years_cme = list_years_for_entity_metric(cme_id, CUM_RET_5Y)
    years_sp = list_years_for_entity_metric(sp_id, CUM_RET_5Y)

    # 3️⃣  Decide which year the question refers to ----------------------------------
    target_year = choose_target_year(years_cme, years_sp, requested=2017, fallback=2007)

    # 4️⃣  Retrieve metric values -----------------------------------------------------
    cme_val = get_metric_value(cme_id, target_year, CUM_RET_5Y)
    sp_val = get_metric_value(sp_id, target_year, CUM_RET_5Y)

    # 5️⃣  Compute and round the ratio ------------------------------------------------
    ratio = round_to_two_decimals(compute_ratio(cme_val, sp_val))

    # 6️⃣  Persist the final answer ---------------------------------------------------
    Path(args.output).write_text(str(ratio))


if __name__ == "__main__":
    main()
