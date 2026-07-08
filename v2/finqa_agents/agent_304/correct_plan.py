import argparse
from tools import (
    get_unrecognized_total_cost,
    get_unrecognized_recognition_period,
    compute_annual_unrecognized_cost,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the annual anticipated unrecognized compensation cost for 2009-12-31.")
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written.")
    args = parser.parse_args()

    # Step 1: Pull the raw inputs from the database via the provided tools
    report_date = "2009-12-31"
    total_cost_billion = get_unrecognized_total_cost(report_date)
    recognition_period_years = get_unrecognized_recognition_period(report_date)

    if total_cost_billion is None or recognition_period_years is None:
        raise ValueError(f"Required data for {report_date} is missing from the database.")

    # Step 2: Compute the annualised cost
    annual_cost_billion = compute_annual_unrecognized_cost(total_cost_billion, recognition_period_years)

    # Step 3: Round to two decimals as in the reference answer (1.23)
    answer_str = f"{annual_cost_billion:.2f}"

    # Step 4: Persist answer
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()