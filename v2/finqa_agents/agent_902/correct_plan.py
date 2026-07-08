import argparse
from pathlib import Path

# Import the abstractions ("tools") that sit on top of the SQLite database
from tools import (
    get_outstanding_shares,
    get_remaining_securities,
    add_numbers,
)


PLAN_CATEGORY = "equity compensation plans approved by security holders"


def main():
    parser = argparse.ArgumentParser(description="Compute the total number of equity compensation plans approved by security holders.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Retrieve the two numeric values we need via dedicated tools.
    # ------------------------------------------------------------------
    shares_to_be_issued = get_outstanding_shares(PLAN_CATEGORY)
    securities_remaining = get_remaining_securities(PLAN_CATEGORY)

    # ------------------------------------------------------------------
    # Step 2: Aggregate the two numbers. We purposefully keep the math in a
    # separate tool call to ensure a multi-hop reasoning chain.
    # ------------------------------------------------------------------
    total_number = add_numbers(shares_to_be_issued, securities_remaining)

    # ------------------------------------------------------------------
    # Step 3: Persist the answer as plain text so the evaluation harness can
    # compare it with the agent’s response later on.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(str(total_number), encoding="utf-8")


if __name__ == "__main__":
    main()
