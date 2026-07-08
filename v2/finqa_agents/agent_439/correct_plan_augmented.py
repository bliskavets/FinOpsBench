import argparse
from pathlib import Path

# Import ONLY through the public tool interface of the augmented env
from tools_augmented import (
    list_available_years,
    list_exposure_metrics,
    list_rating_categories,
    get_exposure_value,
    compute_ratio,
)

# ---------------------------------------------------------------------------
# Encapsulated solver – mirrors the reasoning steps an agent should follow
# ---------------------------------------------------------------------------

def solve(target_year: int = 2016) -> float:
    """Compute the desired 2016 ratio using *only* the exposed tools."""

    # 1) Verify that the requested year is actually present in the DB
    available_years = list_available_years()
    if target_year not in available_years:
        raise RuntimeError(f"Year {target_year} not present in database: {available_years}")

    # 2) Inspect which exposure metrics are tracked; find the correct one
    metrics = list_exposure_metrics()
    # We assume a case-insensitive match for 'net_all_collateral'
    metric_name = next((m for m in metrics if m.lower().startswith("net_all_collateral")), None)
    if metric_name is None:
        raise RuntimeError("Required metric 'net_all_collateral' not found in DB.")

    # 3) Retrieve the available rating categories for that year
    categories_2016 = list_rating_categories(year=target_year)

    # 4) Identify the two buckets of interest via fuzzy matching
    def _find_bucket(predicate):
        return next((cat for cat in categories_2016 if predicate(cat.lower())), None)

    aaa_bucket = _find_bucket(lambda s: "aaa" in s and "aa-" in s)
    a_bucket   = _find_bucket(lambda s: s.startswith("a+/a1"))

    if aaa_bucket is None or a_bucket is None:
        raise RuntimeError("Could not locate both required rating categories in DB.")

    # 5) Fetch the exposure numbers (in millions USD) for the chosen metric & year
    aaa_exposure = get_exposure_value(aaa_bucket, metric_name, target_year)
    a_exposure   = get_exposure_value(a_bucket,   metric_name, target_year)

    if aaa_exposure is None or a_exposure is None:
        raise RuntimeError("Exposure values missing for target categories.")

    # 6) Perform the arithmetic using the provided helper
    ratio = compute_ratio(aaa_exposure, a_exposure, precision=2)
    return ratio

# ---------------------------------------------------------------------------
# CLI entry-point – complies with task requirements
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Derive JPMorgan derivatives exposure ratio from augmented DB.")
    parser.add_argument("--output", required=True, help="File path to write the plain-text answer")
    args = parser.parse_args()

    answer = solve(target_year=2016)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()