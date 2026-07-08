import argparse

from tools import (
    get_total_commitment_amount,
    get_commitment_expiring_amount_for_year,
)


def compute_current_percentage(commitment: str, current_year: int = 2013) -> str:
    """Compute the percentage (as a whole-number string with a % sign) of the
    specified commitment that is considered *current* – i.e., expiring in
    `current_year`.  Rounds to the nearest whole percent.
    """
    total_amount = get_total_commitment_amount(commitment)
    current_amount = get_commitment_expiring_amount_for_year(commitment, current_year)

    # Guard against division by zero – although this dataset never has zero total.
    if total_amount == 0:
        return "0%"

    percent = round((current_amount / total_amount) * 100)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan for determining the portion of standby letters of credit that are current.")
    parser.add_argument("--output", required=True, help="Path to file where the final answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Retrieve the total commitment amount for standby letters.
    # Step 2: Retrieve the amount expiring in 2013.
    # Step 3: Compute the percentage and format it.
    # ------------------------------------------------------------------
    answer = compute_current_percentage("standby letters of credit", current_year=2013)

    # Persist answer for downstream evaluation.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
