import argparse

# Import the public tools that the agent will later have access to.
from tools import (
    fetch_fair_value_for_year,
    compute_percent_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Deterministic script that computes the percent change in fair value per option granted from 2015 to 2016 using the provided tool layer."  # noqa: E501
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer string should be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------
    # Step 1 – Pull the necessary data using the abstraction layer.
    # ------------------------------------------------------------
    value_2015 = fetch_fair_value_for_year(2015)
    value_2016 = fetch_fair_value_for_year(2016)

    # ------------------------------------------------------------
    # Step 2 – Compute the percent change utilising another tool.
    # ------------------------------------------------------------
    percent_change_raw = compute_percent_change(value_2015, value_2016)

    # ------------------------------------------------------------
    # Step 3 – Format the result according to the question.
    # ------------------------------------------------------------
    percent_change_formatted = f"{round(percent_change_raw, 1)}%"

    # ------------------------------------------------------------
    # Step 4 – Persist the answer.
    # ------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(percent_change_formatted)


if __name__ == "__main__":
    main()
