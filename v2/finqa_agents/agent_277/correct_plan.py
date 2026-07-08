import argparse
from tools import (
    get_fully_insured_membership,
    get_total_membership,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of fully-insured members within smart plans & consumer membership."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1️⃣  Fetch the needed figures via the provided tools
    # ------------------------------------------------------------------
    plan_category = "smart"  # shorthand label in the synthetic DB for the required segment
    fully_insured = get_fully_insured_membership(plan_category)
    total_members = get_total_membership(plan_category)

    # ------------------------------------------------------------------
    # Step 2️⃣  Compute the requested percentage
    # ------------------------------------------------------------------
    percent_value = calculate_percentage(fully_insured, total_members, decimals=2)
    answer = f"{percent_value}%"

    # ------------------------------------------------------------------
    # Step 3️⃣  Persist answer so that the evaluation harness can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
