import argparse

# Import just the few tools we actually need from the augmented toolkit
from tools_augmented import (
    get_beginning_balance_2012,
    get_total_adjustments,
    compute_percentage,
)


def main(output_path: str) -> None:
    """Derive the requested portion (percentage) using the augmented tool layer.

    Steps (all via tools):
        1. Fetch the beginning balance at 2012-05-31.
        2. Fetch the cumulative amount of all *adjustment* movements.
        3. Compute |adjustments| ÷ |beginning_balance| as a percentage (1-dp).
        4. Persist the string-formatted result to the caller-supplied path.
    """

    # Step-1: starting balance
    beginning_balance = get_beginning_balance_2012()  # thousands USD

    # Step-2: total adjustments recorded (negative value reduces accrual)
    total_adjustments = get_total_adjustments()       # thousands USD, negative

    # Step-3: translate to % of beginning balance
    percentage = compute_percentage(total_adjustments, beginning_balance, decimal_places=1)

    final_answer = f"{percentage}%"  # e.g. "47.1%"

    # Step-4: write out
    with open(output_path, "w") as fp:
        fp.write(final_answer)


def cli():
    parser = argparse.ArgumentParser(description="Compute portion of beginning balance regulated through adjustments (augmented path).")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be stored.")
    args = parser.parse_args()
    main(args.output)


if __name__ == "__main__":
    cli()
