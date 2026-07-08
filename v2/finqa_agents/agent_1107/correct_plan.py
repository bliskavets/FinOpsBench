import argparse

from tools import get_cumulative_return, subtract


# -----------------------------------------------------------------------------
# correct_plan.py – deterministic reference implementation
# -----------------------------------------------------------------------------
# This script shows, step-by-step, how the final answer can be obtained *only*
# by combining the public tools that will later be available to the agent.
# -----------------------------------------------------------------------------

TARGET_DATE = "12/29/07"
CADENCE_ENTITY = "cadence design systems inc."
SP500_ENTITY = "s & p 500"


def compute_difference() -> str:
    """Return the difference (Cadence – S&P 500) expressed as a percentage
    string with two-decimal precision and a trailing percent sign.
    """

    # 1. Fetch cumulative-return indices for the two entities on the target date
    cadence_return = get_cumulative_return(CADENCE_ENTITY, TARGET_DATE)
    sp500_return = get_cumulative_return(SP500_ENTITY, TARGET_DATE)

    # 2. Subtract using the dedicated arithmetic helper tool
    diff = subtract(cadence_return, sp500_return)

    # 3. Format the result exactly as required (two decimals and a % sign)
    return f"{diff:.2f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute Cadence vs S&P 500 TSR difference for 12/29/07 using public tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer text file")
    args = parser.parse_args()

    answer = compute_difference()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
