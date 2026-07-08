import argparse

# Import augmented toolset abstractions.  The plan below mirrors how an
# ideal agent could chain them together.
from tools_augmented import (
    find_company_id,
    find_metric_id,
    get_metric_amount_by_ids,
    compute_growth_rate,
    format_percentage,
)


def main(output_path: str) -> None:
    """Determine Goldman Sachs' 2011 pre-tax-earnings growth rate vs 2010
    using only the public tool API surface and persist the formatted
    percentage to *output_path*.
    """
    # ------------------------------------------------------------------
    # 1) Resolve dimension identifiers for company & metric.
    # ------------------------------------------------------------------
    company_name = "Goldman Sachs"
    metric_name = "pre_tax_earnings"

    company_id = find_company_id(company_name)
    metric_id = find_metric_id(metric_name)

    # ------------------------------------------------------------------
    # 2) Pull the raw numeric figures for both years via the surrogate IDs.
    # ------------------------------------------------------------------
    earnings_2010 = get_metric_amount_by_ids(company_id, metric_id, 2010)
    earnings_2011 = get_metric_amount_by_ids(company_id, metric_id, 2011)

    # ------------------------------------------------------------------
    # 3) Compute the year-on-year growth percentage.
    # ------------------------------------------------------------------
    growth_pct = compute_growth_rate(previous_year_value=earnings_2010,
                                     current_year_value=earnings_2011)

    # ------------------------------------------------------------------
    # 4) Human-readable formatting (one decimal place, trailing '%').
    # ------------------------------------------------------------------
    answer = format_percentage(growth_pct, decimals=1)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reference solver using augmented toolset.")
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()
    main(args.output)
