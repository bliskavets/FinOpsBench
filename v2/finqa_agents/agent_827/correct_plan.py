import argparse
from pathlib import Path

# Import the abstractions that an agent would also use
from tools import (
    get_company_revenue,
    calculate_percentage_change,
    round_to_whole_percent,
)


def main():
    parser = argparse.ArgumentParser(
        description="Deterministically compute the answer using the same high-level tools an agent must rely on."
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    # Step 1: fetch the atomic datapoints (one tool call each)
    revenue_2011 = get_company_revenue(2011)
    revenue_2010 = get_company_revenue(2010)

    # Step 2: compute the business metric of interest (still via a tool)
    pct_change = calculate_percentage_change(revenue_2011, revenue_2010)

    # Step 3: format the number in the way the question expects
    answer_str = round_to_whole_percent(pct_change)

    # Persist the result so the evaluation script can pick it up
    output_path = Path(args.output)
    output_path.write_text(answer_str)


if __name__ == "__main__":
    main()
