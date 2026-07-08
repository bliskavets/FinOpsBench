import argparse

# Import the read-only helper tools that wrap database access.
from tools import get_highest_base_salary, get_second_highest_base_salary


def main():
    parser = argparse.ArgumentParser(description="Compute the salary-gap answer using only approved tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-by-step deterministic plan (no LLM reasoning involved):
    # 1. Ask the specialised tool for the highest base salary.
    # 2. Ask the specialised tool for the second-highest base salary.
    # 3. Compute the difference.
    # 4. Persist the result as a plain string.
    # ------------------------------------------------------------------
    highest = get_highest_base_salary()
    second_highest = get_second_highest_base_salary()

    difference = highest - second_highest  # 1,230,000 − 675,598 = 554,402

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()