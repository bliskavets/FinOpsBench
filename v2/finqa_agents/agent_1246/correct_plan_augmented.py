import argparse

from tools_augmented import (
    get_company_id,
    fetch_debt_components,
    totalize_debt,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage change in Aon plc total debt (augmented DB)."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step-1: Resolve the company ID for "Aon plc" (names are case-insensitive)
    # ---------------------------------------------------------------------
    aon_company_id = get_company_id("Aon plc")

    # ---------------------------------------------------------------------
    # Step-2: Fetch individual debt components for 2014 and 2015
    # ---------------------------------------------------------------------
    debt_rows_2014 = fetch_debt_components(aon_company_id, 2014)
    debt_rows_2015 = fetch_debt_components(aon_company_id, 2015)

    # ---------------------------------------------------------------------
    # Step-3: Aggregate components to obtain the total figures for each year
    # ---------------------------------------------------------------------
    total_2014 = totalize_debt(debt_rows_2014)
    total_2015 = totalize_debt(debt_rows_2015)

    # ---------------------------------------------------------------------
    # Step-4: Compute year-over-year percentage change
    # ---------------------------------------------------------------------
    pct_change = compute_percentage_change(total_2015, total_2014)

    # Round to a single decimal place as expected in the answer format
    answer_str = f"{round(pct_change, 1)}%"

    # ---------------------------------------------------------------------
    # Step-5: Persist the answer for downstream evaluation
    # ---------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    main()
