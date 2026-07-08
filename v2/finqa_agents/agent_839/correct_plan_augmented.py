import argparse
from tools_augmented import (
    get_default_schedule_name,
    get_schedule_id,
    get_repayment_amount,
    compare_numbers,
    convert_comparison_to_yes_no,
)


def main(output_path: str):
    """Determine whether principal repayments in 2008 exceeded those in 2009
    using the *augmented* tool-chain.

    Reasoning hops:
      1. Identify the default repayment schedule name.
      2. Resolve that name to its numeric schedule_id.
      3. Retrieve repayment amounts for 2008 and 2009 within that schedule.
      4. Compare the two figures symbolically.
      5. Translate the symbolic comparison into the required yes/no answer.
    """

    # Hop 1 – locate the default schedule
    schedule_name = get_default_schedule_name()

    # Hop 2 – obtain its internal identifier
    schedule_id = get_schedule_id(schedule_name)

    # Hop 3 – fetch repayment figures
    amount_2008 = get_repayment_amount(schedule_id, "2008")
    amount_2009 = get_repayment_amount(schedule_id, "2009")

    # Hop 4 – numerical comparison
    comparison = compare_numbers(amount_2008, amount_2009)

    # Hop 5 – map to yes/no
    answer = convert_comparison_to_yes_no(comparison)

    # Persist answer so the evaluation harness can read it
    with open(output_path, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute if 2008 principal repayments were greater than 2009 (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()
    main(args.output)
