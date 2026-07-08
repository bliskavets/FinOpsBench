import argparse
from tools import (
    get_contractual_obligation_for_year,
    get_remaining_private_equity_commitment,
)

def compute_revised_2019_commitment():
    """Follow the reasoning steps needed to answer the question.

    Step-1: Retrieve the total contractual-obligation amount that the
            company has already scheduled for 2019 (in millions).
    Step-2: Retrieve the still-outstanding commitment to the private-equity
            funds (in millions).
    Step-3: Assume that the outstanding commitment is paid in 2019 and add
            it to the scheduled 2019 total.
    """
    scheduled_2019_total = get_contractual_obligation_for_year("total", 2019)
    if scheduled_2019_total is None:
        raise RuntimeError("Unable to locate 2019 total contractual obligation in DB.")

    remaining_pe_commitment = get_remaining_private_equity_commitment()

    revised_total = scheduled_2019_total + remaining_pe_commitment
    return revised_total


def main(output_path: str):
    answer = compute_revised_2019_commitment()
    # The problem statement expects the answer as an integer in millions, no
    # additional formatting.
    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Calculate total 2019 commitment after including remaining PE obligation.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()
    main(args.output)
