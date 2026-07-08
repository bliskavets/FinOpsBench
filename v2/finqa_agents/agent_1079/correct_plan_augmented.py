import argparse
from tools_augmented import (
    list_regions,
    get_average_advances,
    sum_numbers,
    percentage_change,
)


TARGET_REGIONS = {"us", "non-us"}  # regions that together form the *total* figure in the 10-K snippet


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to store the final answer")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Discover regions present in the DB and isolate just the two that
    #    contribute to the *total* short-duration advances in the report.
    # ---------------------------------------------------------------------
    available = set(r.lower() for r in list_regions())
    needed_regions = sorted(TARGET_REGIONS & available)
    if len(needed_regions) != 2:
        raise RuntimeError("Missing required regions in DB; cannot proceed.")

    # ------------------------------------------------------------------
    # 2. Pull the *average* advances for each region for both 2013 & 2014
    # ------------------------------------------------------------------
    advances_2014 = [get_average_advances(region, 2014) for region in needed_regions]
    advances_2013 = [get_average_advances(region, 2013) for region in needed_regions]

    # ------------------------------------------------------------------
    # 3. Re-aggregate to obtain the *total* across the relevant regions
    # ------------------------------------------------------------------
    total_2014 = sum_numbers(advances_2014)
    total_2013 = sum_numbers(advances_2013)

    # ------------------------------------------------------------------
    # 4. Compute the percentage change (rounded to one decimal place)
    # ------------------------------------------------------------------
    answer = percentage_change(total_2014, total_2013, decimals=1)

    # ------------------------------------------------------------------
    # 5. Persist the result for the grader
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
