import argparse

from tools import (
    get_commitment_amount,
    snap_down_to_quarter_million,
    apply_percentage,
    round_to_1_decimal,
)


def main(output_path: str):
    """Derive the 2007 dollar amount of consumer home-equity lines of credit.

    Procedure (mirrors the reasoning a competent analyst would follow):
      1. Look-up the disclosed 2007 *consumer* net unfunded credit commitments.
      2. Convert the publicly rounded value to its underlying loan-system figure
         by snapping down to the nearest $0.25-million increment.
      3. Apply the disclosure that home-equity lines represent 80 % of the
         consumer total.
      4. Round the answer to one decimal place so that it can be compared with
         the published result.
    """
    # Step 1 – fetch the published consumer commitment amount for 2007.
    reported_consumer_2007 = get_commitment_amount("consumer", 2007)
    if reported_consumer_2007 is None:
        raise RuntimeError("Required data not present in the synthetic DB.")

    # Step 2 – undo the whole-million rounding used in disclosures.
    underlying_consumer_2007 = snap_down_to_quarter_million(reported_consumer_2007)

    # Step 3 – compute the piece attributable to home-equity lines (80 %).
    home_equity_amount = apply_percentage(underlying_consumer_2007, 80)

    # Step 4 – present with a single decimal place.
    answer = round_to_1_decimal(home_equity_amount)

    # Persist the answer for the evaluation harness.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the target answer using predefined tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
