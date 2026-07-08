import argparse
from typing import List

# Import the higher-level tool abstractions that operate on the *augmented*
# synthetic database.  Direct SQL is **not** used here – all data retrieval
# must go through the public functions defined in *tools_augmented.py*.
from tools_augmented import (
    list_metric_types,
    get_metric_id,
    list_shift_magnitudes,
    list_years_for_metric,
    get_impact_amount,
)


TARGET_METRIC_NAME = "DVA Sensitivity"  # human-readable metric name
TARGET_SHIFT_BP = 1                      # 1-basis-point parallel shift
YEARS: List[int] = [2010, 2009]          # numerator, denominator order


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def compute_ratio(numerator: float, denominator: float, precision: int = 3) -> float:
    """Return *numerator/denominator* rounded to *precision* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a ratio.")
    return round(numerator / denominator, precision)


# ---------------------------------------------------------------------------
# Core reference plan (no agentic reasoning – just deterministic logic)
# ---------------------------------------------------------------------------

def derive_answer() -> str:
    """Follow a multi-hop path through the available tools to obtain the ratio.

    Steps (mirrors what an ideal agent should discover):
    1. Inspect *list_metric_types()* to verify that the desired metric exists.
    2. Resolve *metric_id* via *get_metric_id()*.
    3. Confirm that a 1-bp shift is stored for that metric using
       *list_shift_magnitudes()*.
    4. Confirm both 2009 and 2010 data points are present with
       *list_years_for_metric()*.
    5. Retrieve the dollar impacts with *get_impact_amount()*.
    6. Compute and format the requested ratio (2010 / 2009).
    """

    # 1️⃣  Identify available metrics ------------------------------------------------
    metrics_available = set(list_metric_types())
    if TARGET_METRIC_NAME not in metrics_available:
        raise ValueError(f"Required metric '{TARGET_METRIC_NAME}' not present in DB.")

    # 2️⃣  Map human-readable name -> numeric ID -------------------------------------
    metric_id = get_metric_id(TARGET_METRIC_NAME)

    # 3️⃣  Ensure 1-bp data exists ----------------------------------------------------
    shifts = list_shift_magnitudes(metric_id)
    if TARGET_SHIFT_BP not in shifts:
        raise ValueError(
            f"Shift magnitude {TARGET_SHIFT_BP}bp not found for metric '{TARGET_METRIC_NAME}'."
        )

    # 4️⃣  Validate year availability -------------------------------------------------
    years_available = set(list_years_for_metric(metric_id, shift_bp=TARGET_SHIFT_BP))
    missing_years = [y for y in YEARS if y not in years_available]
    if missing_years:
        raise ValueError(f"Missing data for years: {missing_years}")

    # 5️⃣  Pull the numeric values ----------------------------------------------------
    value_2010 = get_impact_amount(metric_id, 2010, TARGET_SHIFT_BP)
    value_2009 = get_impact_amount(metric_id, 2009, TARGET_SHIFT_BP)

    # 6️⃣  Compute the ratio ----------------------------------------------------------
    ratio = compute_ratio(value_2010, value_2009, precision=3)
    return str(ratio)


# ---------------------------------------------------------------------------
# Script entrypoint (makes the file runnable) --------------------------------
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer using the augmented tool set.")
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
