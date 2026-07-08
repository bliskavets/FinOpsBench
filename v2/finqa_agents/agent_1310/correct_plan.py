import argparse

from tools import (
    get_asbestos_case_count,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Use available tools to compute the 2010 percentage decline in asbestos cases compared with 2009."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # Step 1 ─ fetch the relevant numbers via the database abstraction tools
    cases_2009 = get_asbestos_case_count(2009)
    cases_2010 = get_asbestos_case_count(2010)

    # Step 2 ─ convert the raw numbers into a percentage change string
    answer = compute_percentage_change(cases_2009, cases_2010, decimals=1)

    # Step 3 ─ persist the answer so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()