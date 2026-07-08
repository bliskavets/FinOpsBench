import argparse

# Import augmented tools
from tools_augmented import (
    list_intangible_asset_categories,
    list_available_metrics,
    get_category_metric,
    inverse_as_percentage,
)


# ---------------------------------------------------------------------------
# Helper functions implementing a *multi-hop* reasoning path
# ---------------------------------------------------------------------------

def _identify_trademark_category() -> str:
    """Return the exact category name that corresponds to trademarks.

    We purposefully search only the *intangible* categories and perform a
    case-insensitive comparison so that the logic is robust to potential
    capitalisation differences in the DB.  If for whatever reason the exact
    string 'trademarks' is not present we would, in a real scenario, fall back
    to alias resolution – but for the current data set the direct match exists.
    """
    for cat in list_intangible_asset_categories():
        if cat.lower() == "trademarks":
            return cat  # return canonical spelling stored in DB
    raise ValueError("Could not locate 'trademarks' in intangible asset categories")


def _obtain_useful_life_years(category_name: str) -> float:
    """Retrieve the weighted-average useful life (in *years*) for the category."""
    # Step 1: list available metrics so that the logic is discoverable.
    metrics = list_available_metrics(category_name)
    target_metric = None
    for m in metrics:
        if m.lower() == "weighted_average_useful_life":
            target_metric = m
            break
    if target_metric is None:
        raise ValueError("Required metric not found for category: " + category_name)

    # Step 2: fetch its value (metric_value, metric_unit).
    value, unit = get_category_metric(category_name, target_metric)
    if unit.lower() != "years":
        raise ValueError(f"Unexpected unit for useful life metric: {unit}")
    return float(value)


def main(output_path: str):
    # 1. Identify canonical category for trademarks.
    trademark_cat = _identify_trademark_category()

    # 2. Obtain its weighted-average useful life (years).
    useful_life_years = _obtain_useful_life_years(trademark_cat)

    # 3. Convert to average yearly amortisation rate (percentage string, 1 decimal).
    amort_rate = inverse_as_percentage(useful_life_years, decimals=1)

    # 4. Persist answer.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(amort_rate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute average yearly amortisation rate for trademarks (augmented DB).")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
