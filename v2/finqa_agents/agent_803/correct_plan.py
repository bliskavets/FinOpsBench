import argparse

from tools import (
    get_average_cds_exclusion,
    compute_percent_change,
    round_and_format_percent,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent change in average CDs excluded between 2013 and 2014."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # 1️⃣  Retrieve the needed figures (in billions of USD)
    cds_2014_bil = get_average_cds_exclusion(2014)
    cds_2013_bil = get_average_cds_exclusion(2013)

    # 2️⃣  Compute percentage change from 2013 → 2014
    pct_change = compute_percent_change(cds_2014_bil, cds_2013_bil)

    # 3️⃣  Round and format as required
    answer = round_and_format_percent(pct_change)

    # 4️⃣  Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
