import argparse
from tools_augmented import (
    get_stock_option_grants,
    compute_weighted_average,
    compute_difference,
    compute_percentage_change,
)


def weighted_avg_for_year(year: int) -> float:
    """Helper that fetches all STOCK_OPTION grants for *year* and
    returns the grant-size–weighted average fair value.
    """
    grants = get_stock_option_grants(year)
    if not grants:
        raise ValueError(f"No STOCK_OPTION grants found for year {year}.")

    values, quantities = zip(*grants)  # type: ignore[misc]
    return compute_weighted_average(values, quantities)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in weighted-average fair value of "
            "stock-option grants from 2015 to 2016 using augmented tools."
        )
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------
    # 1. Derive weighted-average fair value for each year
    # ---------------------------------------------------------
    fair_2015 = weighted_avg_for_year(2015)
    fair_2016 = weighted_avg_for_year(2016)

    # ---------------------------------------------------------
    # 2. Translate those into a percentage change figure
    # ---------------------------------------------------------
    delta = compute_difference(fair_2016, fair_2015)
    pct_change = compute_percentage_change(delta, fair_2015)

    # ---------------------------------------------------------
    # 3. Format with one decimal place, append percent symbol
    # ---------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
