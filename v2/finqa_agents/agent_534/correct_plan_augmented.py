import argparse

from tools_augmented import (
    list_all_reporting_dates,
    list_business_lines,
    get_vehicle_count,
    compute_ratio,
)


# ---------------------------------------------------------------------------
# Correct plan for the augmented environment
# ---------------------------------------------------------------------------
# 1.   Discover which reporting dates exist (tool: list_all_reporting_dates).
# 2.   Select the date that matches the wording in the question
#      "as of december 31 , 2015"  -> ISO date string "2015-12-31".
# 3.   Sanity-check that this date is actually present in the DB.
# 4.   (Optional but demonstrative) fetch available business lines to validate
#      the spelling we are going to use in subsequent tool calls.
# 5.   Retrieve vehicle counts for:
#        • residential (numerator)
#        • large-container industrial (denominator)
#      using the get_vehicle_count tool.
# 6.   Compute the formatted ratio via compute_ratio.
# 7.   Persist the answer to the file provided by --output.
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of residential to large-container industrial vehicles (2015-12-31) using the augmented toolset.")
    parser.add_argument("--output", required=True, help="Path where the final answer will be written")
    args = parser.parse_args()

    # Step 1 – discover reporting dates
    available_dates = list_all_reporting_dates()

    # Step 2 – the question explicitly says “as of december 31 , 2015”
    target_date = "2015-12-31"

    # Step 3 – sanity-check the date exists so the code fails loudly if the DB is wrong
    if target_date not in available_dates:
        raise RuntimeError(f"Expected reporting date {target_date} not found in DB. Available: {available_dates}")

    # Step 4 – optional: verify business lines are present (multi-hop demonstration)
    required_lines = {"residential", "large-container industrial"}
    business_lines = set(list_business_lines())
    if not required_lines.issubset(business_lines):
        missing = required_lines - business_lines
        raise RuntimeError(f"Missing business lines in DB: {missing}")

    # Step 5 – retrieve the vehicle counts
    residential_cnt = get_vehicle_count("residential", target_date)
    industrial_cnt  = get_vehicle_count("large-container industrial", target_date)

    # Step 6 – compute the ratio (formatted with 1 decimal place, trailing .0 stripped)
    answer = compute_ratio(residential_cnt, industrial_cnt, decimals=1)

    # Step 7 – write out the answer
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
