import argparse

# Import the public-facing tools that an agent will also have access to.
from tools import (
    get_published_free_cash_flow,
    round_to_nearest_million,
    get_capital_spending,
    absolute_value,
    add_numbers,
)


def compute_answer() -> float:
    """Compute 2007 free cash flow *without* capital spending.

    Steps (each relying on an exposed tool):
    1. Fetch published 2007 free cash flow.
    2. Round it to the nearest whole million (management’s presentation).
    3. Fetch 2007 capital-spending cash outflow.
    4. Convert the (negative) cap-ex figure to its absolute value.
    5. Add the rounded free cash flow and the absolute cap-ex amount.
    """

    # Step 1 – obtain published FCF for 2007.
    fcf_raw = get_published_free_cash_flow(2007)  # 440.4

    # Step 2 – round to the nearest whole million (440).
    fcf_rounded = round_to_nearest_million(fcf_raw)

    # Step 3 – obtain reported capital spending (-308.5).
    capex_raw = get_capital_spending(2007)

    # Step 4 – convert to a positive number (308.5).
    capex_positive = absolute_value(capex_raw)

    # Step 5 – add the two figures (440 + 308.5 = 748.5).
    result = add_numbers(fcf_rounded, capex_positive)

    # Ensure one decimal place to mirror source presentation.
    return round(result, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute answer using the public tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer_value = compute_answer()

    # Persist the answer as plain text (no extra formatting).
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer_value))


if __name__ == "__main__":
    main()