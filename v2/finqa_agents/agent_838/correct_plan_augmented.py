import argparse

from tools_augmented import (
    lookup_asset_id,
    list_dates_for_asset_id,
    get_cumulative_return_value,
    calculate_percentage_growth,
)


def derive_citi_growth_augmented():
    """Derive Citi five-year cumulative-return growth using the augmented toolset.

    Logical steps (mirrors how an autonomous agent should reason):
    1. Resolve ticker symbol "CITI" → internal asset_id (abstracts away schema).
    2. Discover every date for which cumulative-return observations exist.
    3. Identify the first observation that belongs to the base year 2010 and
       the last observation that belongs to the target year 2015.
    4. Pull the numeric return values for those two boundary dates.
    5. Feed the two numbers into the generic percentage-growth utility.
    """

    # 1. Symbol → asset_id
    citi_id = lookup_asset_id("CITI")

    # 2. All observation dates for CITI
    all_dates = list_dates_for_asset_id(citi_id)

    # 3. Boundary dates selection
    start_dates = [d for d in all_dates if d.endswith("2010")]
    end_dates = [d for d in all_dates if d.endswith("2015")]

    if not start_dates:
        raise ValueError("No 2010 starting date found for CITI.")
    if not end_dates:
        raise ValueError("No 2015 ending date found for CITI.")

    # There should be exactly one, but take the first just in case
    start_date = start_dates[0]
    end_date = end_dates[0]

    # 4. Retrieve numeric values
    start_val = get_cumulative_return_value(citi_id, start_date)
    end_val = get_cumulative_return_value(citi_id, end_date)

    # 5. Compute percentage growth, formatted
    growth = calculate_percentage_growth(start_val, end_val)

    return growth


def main():
    parser = argparse.ArgumentParser(
        description="Compute Citi cumulative-return growth (2010→2015) using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    answer = derive_citi_growth_augmented()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
