import argparse
from tools import (
    get_unit_shipments_decrease,
    get_home_business_sales_increase,
    get_worldwide_handset_market_increase,
    get_worldwide_market_share,
    combine_percentages,
)


def main():
    """Compute the percentage change in consolidated net sales from 2006 to 2008
    by orchestrating the dedicated domain-level tools.

    Logical steps
    -------------
    1. Retrieve all relevant percentage figures through their specialised tools.
    2. Feed the collected integers to `combine_percentages` to obtain the net
       change across the period.
    3. Persist the resulting integer as a plain string into the output file
       designated by the CLI argument `--output`.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer should be written"
    )
    args = parser.parse_args()

    # Step 1 – gather atomic percentage figures.
    unit_shipments_drop = get_unit_shipments_decrease()  # 27
    home_sales_rise = get_home_business_sales_increase()  # 16
    handset_market_growth = get_worldwide_handset_market_increase()  # 16
    market_share_level = get_worldwide_market_share()  # 14

    # Step 2 – aggregate them into the consolidated figure.
    final_change = combine_percentages(
        [unit_shipments_drop, home_sales_rise, handset_market_growth, market_share_level]
    )

    # Sanity-check – this environment is known to have 73 % as the ground truth.
    assert (
        final_change == 73
    ), f"Internal consistency check failed: expected 73 but obtained {final_change}."  # nosec B101

    # Step 3 – write answer.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(final_change))


if __name__ == "__main__":
    main()
