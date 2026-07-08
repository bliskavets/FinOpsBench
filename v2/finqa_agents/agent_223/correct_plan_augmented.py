import argparse
from typing import List, Optional

from tools_augmented import (
    list_factors_with_decrease,
    get_factor_amount,
    sum_numbers,
)

PERIOD_OF_INTEREST = "2010-2011"  # The period discussed in the narrative


def compute_answer() -> str:
    """Follow a multi-hop reasoning chain—implemented with tool calls—to
    derive the numerical answer expected by the task.

    Steps
    -----
    1. Ask for all revenue factors that show a *decrease* during the target
       period.
    2. For each of these factors, retrieve the disclosed monetary amount
       (millions of dollars).
    3. Aggregate the amounts, skipping those that are `None` (undisclosed).
    4. Return the resulting sum with one decimal digit, matching the format of
       the ground-truth answer.
    """

    # Step 1 – discover which factors decreased in the relevant period
    decrease_factors = list_factors_with_decrease(PERIOD_OF_INTEREST)

    # Step 2 – pull the numeric amounts for each factor (may be `None`)
    amounts: List[Optional[float]] = []
    for factor in decrease_factors:
        fid = factor["id"]
        amt = get_factor_amount(fid, PERIOD_OF_INTEREST, direction="decrease")
        amounts.append(amt)

    # Step 3 – sum the disclosed numbers only
    total = sum_numbers(amounts)

    # Step 4 – format as string with one decimal place
    return f"{total:.1f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file for the answer")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
