import argparse

from tools_augmented import (
    resolve_region_alias,
    get_region_acres,
    get_total_company_acres,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of net undeveloped acres located in the U.S. in 2015 using the augmented tool-chain."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    target_year = 2015

    # ------------------------------------------------------------------
    # 1. Resolve the textual region name ("u.s.") → numeric region_id.
    # ------------------------------------------------------------------
    us_region_id = resolve_region_alias("u.s.")

    # ------------------------------------------------------------------
    # 2. Retrieve the U.S. acreage figure and the company-wide total.
    # ------------------------------------------------------------------
    us_acres = get_region_acres(us_region_id, target_year)
    total_acres = get_total_company_acres(target_year)

    # ------------------------------------------------------------------
    # 3. Compute the percentage (rounded to one decimal place).
    # ------------------------------------------------------------------
    answer = calculate_percentage(us_acres, total_acres, decimals=1)

    # ------------------------------------------------------------------
    # 4. Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
