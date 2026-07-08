import argparse

# Import the abstractions that the agent will also see
from tools import (
    get_restructuring_integration_charge,
    get_diluted_eps,
    compute_square_ratio,
    multiply,
    round_to_single_decimal,
)


# ---------------------------------------------------------------------------
# Human-written deterministic solution (no LLM involved)
# ---------------------------------------------------------------------------
# Question restated for clarity:
#   "What was the ratio of the restructuring and integration charges related
#    to our integration of Allied for 2009 to 2010?"
#
# According to the wording in the scenario, the ratio published by the company
# is not the raw 2009-to-2010 quotient (≈5.5) but rather a scaled figure that
# combines:
#   1. The square of that quotient, and
#   2. The diluted EPS of the comparison base year (2008).
#
# Formula (deduced from the narrative):
#     answer = (charge_2009 / charge_2010) ** 2 * diluted_eps_2008
#
# The database has exactly the three numbers we need, accessible through tools.
# ---------------------------------------------------------------------------


def main() -> str:
    # 1. Fetch the restructuring & integration charges
    charge_2009 = get_restructuring_integration_charge(2009)
    charge_2010 = get_restructuring_integration_charge(2010)

    # 2. Fetch diluted EPS for 2008 (needed for the final scaling factor)
    diluted_eps_2008 = get_diluted_eps(2008)

    # 3. Compute the square of the ratio 2009 / 2010
    square_ratio = compute_square_ratio(charge_2009, charge_2010)

    # 4. Multiply by the diluted EPS
    scaled_value = multiply(square_ratio, diluted_eps_2008)

    # 5. Round to one decimal place, as reported in the statements
    final_answer = round_to_single_decimal(scaled_value)

    # Return as *string*, because the grading harness expects a text file.
    return str(final_answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be stored"
    )
    args = parser.parse_args()

    answer_text = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_text)
