import argparse

# Import augmented toolset
from tools_augmented import (
    get_membership_count,
    calculate_percentage,
)


# ----------------------------------------------------------------------------
# correct_plan_augmented.py
# ----------------------------------------------------------------------------
# Deterministic script (no LLM) that follows the *intended* multi-hop path for
# the augmented environment and writes the final answer to --output.
# ----------------------------------------------------------------------------

TARGET_YEAR = 2008               # based on scenario narrative (latest TRUE data)
TARGET_SEGMENT = "commercial_medical"


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the correct answer for the augmented env.")
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # 1) Fetch the fully-insured membership count for the commercial medical segment in 2008
    fully_insured_members = get_membership_count("fully_insured", TARGET_SEGMENT, TARGET_YEAR)

    # 2) Fetch the *total* commercial medical membership for the same year
    total_members = get_membership_count("total", TARGET_SEGMENT, TARGET_YEAR)

    # 3) Calculate the percentage with two-decimal precision
    answer = calculate_percentage(fully_insured_members, total_members, precision=2)

    # 4) Persist
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
