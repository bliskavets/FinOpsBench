import argparse
from tools_augmented import (
    search_companies,
    get_total_debt,
    calculate_percentage_change,
)


def identify_target_company() -> str:
    """Heuristic helper to pick the company that matches the narrative.

    In the augmented database the real figures described in the scenario
    belong to the company whose name contains the word "target".  We use the
    provided *search_companies* tool to locate it in a model-agnostic way so
    that the rest of the logic does not rely on hard-coding an internal
    identifier.
    """
    matches = search_companies("target")  # case-insensitive substring search
    if not matches:
        raise RuntimeError("Could not locate the company that contains 'target' in its name.")
    # If multiple companies happened to match, pick the first alphabetically
    return sorted(matches)[0]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in total debt from 2013 to 2014 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    # Step 1 – Figure out which company the narrative refers to
    company = identify_target_company()

    # Step 2 – Retrieve the total-debt figures for 2013 and 2014 via the helper tool
    debt_2013 = get_total_debt(company, 2013)
    debt_2014 = get_total_debt(company, 2014)

    if debt_2013 is None or debt_2014 is None:
        raise RuntimeError("Could not retrieve the necessary total-debt figures from the database.")

    # Step 3 – Compute the percentage change
    pct_change = calculate_percentage_change(debt_2013, debt_2014)

    # Step 4 – Format the answer to one decimal place followed by a percent sign
    answer = f"{pct_change:.1f}%"

    # Step 5 – Persist the answer so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
