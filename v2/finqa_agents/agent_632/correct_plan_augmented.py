import argparse
from typing import List

# Import the (augmented) high-level helper functions that emulate the tool calls
from tools_augmented import (
    list_grant_ids_for_year,
    get_valuation_for_grant,
    compute_average,
    compute_percentage_decline,
)


TARGET_METRIC = "weighted_avg_estimated_fair_value"
YEARS = [2011, 2012]


def fetch_metric_for_year(year: int) -> float:
    """Return the value of TARGET_METRIC for *year*.

    The augmented database may contain multiple grants per year, so we:
      1. enumerate all grant IDs for the requested year,
      2. retrieve the metric for each grant (if present),
      3. average the values (if more than one).
    """
    grant_ids: List[int] = list_grant_ids_for_year(year)
    if not grant_ids:
        raise RuntimeError(f"No grants found for year {year}")

    # Collect metric values for all grants where it exists (others return None)
    values: List[float] = []
    for g_id in grant_ids:
        val = get_valuation_for_grant(g_id, TARGET_METRIC)
        if val is not None:
            values.append(val)

    if not values:
        raise RuntimeError(f"{TARGET_METRIC} not found for any grant in {year}")

    # If multiple values exist, average them to obtain the yearly figure
    return compute_average(values, decimals=4)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the percentage decline in weighted-average estimated fair values of stock options granted from 2011 to 2012 (augmented DB version).",
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Obtain the metric for each relevant year using the helper above
    # ------------------------------------------------------------------
    value_2011 = fetch_metric_for_year(2011)
    value_2012 = fetch_metric_for_year(2012)

    # ------------------------------------------------------------------
    # 2. Compute the percentage decline between the two years
    # ------------------------------------------------------------------
    decline_str = compute_percentage_decline(value_2011, value_2012, decimals=1)

    # ------------------------------------------------------------------
    # 3. Persist result so the evaluation harness can compare answers
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(decline_str)


if __name__ == "__main__":
    main()
