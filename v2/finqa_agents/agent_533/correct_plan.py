import argparse
from tools import (
    list_years_with_allowance_type,
    get_allowance_amount_for_year,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute total allowance for borrowed funds used during construction"
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: discover which fiscal years contain the required allowance
    # ------------------------------------------------------------------
    borrowed_years = list_years_with_allowance_type("borrowed")

    # ------------------------------------------------------------------
    # Step 2: accumulate the allowance amounts year-by-year using the
    #         dedicated tool.  This enforces a multi-hop reasoning path:
    #         1) obtain the years, 2) fetch each year’s figure, 3) sum.
    # ------------------------------------------------------------------
    total_amount = 0
    for yr in borrowed_years:
        amt = get_allowance_amount_for_year(yr, "borrowed")
        total_amount += amt

    # ------------------------------------------------------------------
    # Step 3: write the result as a simple string so the evaluation script
    #         can compare it directly against the ground-truth answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fout:
        fout.write(str(total_amount))


if __name__ == "__main__":
    main()
