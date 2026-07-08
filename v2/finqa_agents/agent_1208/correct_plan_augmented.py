import argparse

from tools_augmented import (
    get_category_id_from_alias,
    get_sales_metric,
    get_revenue_components,
    sum_values,
    calculate_percentage,
)


def main():
    """Derive the share of the Men category in 2006 total net revenues
    using only the public abstractions exposed in tools_augmented.py.
    The calculation purposefully takes a *multi-hop* route:
        1. Resolve the textual alias "Men" to a canonical category id.
        2. Retrieve the Men net-sales metric for 2006.
        3. Obtain the full dictionary of revenue components for 2006.
        4. Compute total net revenues by summing "net_sales_thousands" and
           "license_revenues_thousands" (instead of directly asking for the
           pre-calculated total row), thus exercising the helper `sum_values`.
        5. Express Men sales as a percentage of total revenues with a single
           decimal place via `calculate_percentage`.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the canonical category id corresponding to the alias.
    # ------------------------------------------------------------------
    men_cat_id = get_category_id_from_alias("Men")

    # ------------------------------------------------------------------
    # 2. Fetch Men net sales for 2006 (in thousands).
    # ------------------------------------------------------------------
    men_net_sales_2006 = get_sales_metric(men_cat_id, 2006, "net_sales_thousands")

    # ------------------------------------------------------------------
    # 3. Retrieve all revenue components for 2006 and compute total.
    # ------------------------------------------------------------------
    comps_2006 = get_revenue_components(2006)
    total_revenues_2006 = sum_values([
        comps_2006["net_sales_thousands"],
        comps_2006["license_revenues_thousands"],
    ])

    # ------------------------------------------------------------------
    # 4. Calculate the desired percentage with one decimal.
    # ------------------------------------------------------------------
    answer = calculate_percentage(men_net_sales_2006, total_revenues_2006, decimals=1)

    # ------------------------------------------------------------------
    # 5. Persist answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
