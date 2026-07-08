import argparse
from typing import List

# Import augmented toolset that models what an agent will have.
from tools_augmented import (
    get_metric_id_by_name,
    list_years_for_metric,
    get_metric_value,
    compute_average,
)

###############################################################################
# Helper util – same rounding convention we saw in the filing (nearest 0.5).
###############################################################################

def round_to_nearest_half(x: float) -> float:
    """Round *x* to the nearest 0.5 (half-million)."""
    return round(x * 2) / 2.0


###############################################################################
# Deterministic, non-agentic solution plan that chains the augmented tools.
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the average interest income for 2017 & 2018 using the AUGMENTED tool set."
    )
    parser.add_argument(
        "--output", required=True, help="File that will receive the textual answer."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve the metric ID corresponding to the human-readable name
    #    "interest_income".  (1st hop.)
    # ------------------------------------------------------------------
    interest_metric_id = get_metric_id_by_name("interest_income")

    # ------------------------------------------------------------------
    # 2. Discover which fiscal years have data recorded for that metric.
    #    (2nd hop.)
    # ------------------------------------------------------------------
    available_years: List[int] = list_years_for_metric(interest_metric_id)

    # The question specifically asks for 2017 and 2018.
    target_years = [yr for yr in available_years if yr in {2017, 2018}]
    if len(target_years) != 2:
        raise RuntimeError(
            f"Expected both 2017 and 2018 to be present, found {target_years}."
        )

    # ------------------------------------------------------------------
    # 3. Retrieve the annual interest-income numbers for the two years.
    #    (3rd hop per year.)
    # ------------------------------------------------------------------
    values: List[float] = [get_metric_value(interest_metric_id, yr) for yr in target_years]

    # ------------------------------------------------------------------
    # 4. Compute their arithmetic mean.
    # ------------------------------------------------------------------
    avg_raw = compute_average(values)

    # ------------------------------------------------------------------
    # 5. Apply rounding to the nearest 0.5 million, mirroring the filing.
    # ------------------------------------------------------------------
    avg_rounded = round_to_nearest_half(avg_raw)

    # Format: remove trailing zeros & decimal point when not needed.
    answer_str = f"{avg_rounded:.1f}".rstrip("0").rstrip(".")

    # ------------------------------------------------------------------
    # 6. Persist the answer so that downstream evaluation can compare.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    main()
