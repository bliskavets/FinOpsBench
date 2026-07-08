import argparse

# Import the high-level abstractions ("tools") that the agent will later
# have access to.  Here we hard-code the correct plan using exactly the
# same public interface.
from tools import (
    get_pre_tax_earnings,
    compute_growth_rate,
    format_percentage,
)


def main(output_path: str) -> None:
    """Compute the percentage change in pre-tax earnings for 2011 vs 2010
    and write the formatted answer to *output_path*.
    """
    # Step 1 – pull the individual figures from the (synthetic) database.
    earnings_2010 = get_pre_tax_earnings(2010)
    earnings_2011 = get_pre_tax_earnings(2011)

    # Step 2 – calculate the YoY growth rate.
    growth_rate = compute_growth_rate(previous_year_value=earnings_2010,
                                      current_year_value=earnings_2011)

    # Step 3 – format it as a human-readable percentage with 1 decimal place.
    answer = format_percentage(growth_rate, decimals=1)

    # Persist the answer for the evaluation harness.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve the task using the reference plan.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
