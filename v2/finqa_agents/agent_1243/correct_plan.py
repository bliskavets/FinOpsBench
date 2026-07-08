import argparse

# Import the abstractions (tools) the agent will ultimately use
from tools import (
    get_commercial_medical_membership,
    get_total_commercial_medical_membership,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Correct plan (deterministic, no LLM involved)
    # 1. Fetch the fully-insured commercial medical membership count.
    # 2. Fetch the TOTAL commercial medical membership count.
    # 3. Compute the percentage and format it with two decimals.
    # 4. Persist the result so the evaluation script can read it.
    # ------------------------------------------------------------------

    fully_insured_members = get_commercial_medical_membership("fully_insured")
    total_members = get_total_commercial_medical_membership()

    answer = calculate_percentage(fully_insured_members, total_members, precision=2)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
