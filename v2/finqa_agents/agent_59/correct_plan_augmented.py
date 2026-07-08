import argparse
from tools_augmented import (
    get_minimum_commitment_amount_for_year,
    get_total_minimum_sponsorship_commitments,
    calculate_percentage_whole,
)


def main(output_path: str):
    """Compute the percentage of total minimum sponsorship/marketing payments
    that is scheduled for 2018 and persist it to *output_path*.

    The calculation follows three explicit steps using the higher-level tools that
    operate on the augmented synthetic_finance.db:

    1. Look up the guaranteed ("minimum") commitment amount tied to the year
       label "2018".
    2. Retrieve the pre-computed total of all minimum commitments across the
       disclosure horizon.
    3. Convert the ratio to a whole-number percentage (rounded) and emit it as a
       string such as "12%".
    """

    # ------------------------------------------------------------------
    # Step 1 – obtain the 2018 minimum sponsorship figure
    # ------------------------------------------------------------------
    amount_2018 = get_minimum_commitment_amount_for_year("2018")

    # ------------------------------------------------------------------
    # Step 2 – obtain the total of all minimum commitments
    # ------------------------------------------------------------------
    total_minimum = get_total_minimum_sponsorship_commitments()

    # ------------------------------------------------------------------
    # Step 3 – compute whole-number percentage and write result
    # ------------------------------------------------------------------
    answer = calculate_percentage_whole(amount_2018, total_minimum)

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the answer to the sponsorship percentage question (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()
    main(args.output)
