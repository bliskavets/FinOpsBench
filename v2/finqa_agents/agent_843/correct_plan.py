import argparse

# Import the abstractions ("tools") that were prepared in step-3
from tools import (
    get_commitment_amount_2017,
    get_total_commitments_2017,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer must be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch the raw numbers we need via the provided tools
    # ------------------------------------------------------------------
    credit_card_2017 = get_commitment_amount_2017("credit card lines")
    total_2017 = get_total_commitments_2017()

    # ------------------------------------------------------------------
    # 2. Calculate the percentage using the helper tool
    # ------------------------------------------------------------------
    answer = calculate_percentage(credit_card_2017, total_2017, round_to_int=True)

    # ------------------------------------------------------------------
    # 3. Persist the final answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
