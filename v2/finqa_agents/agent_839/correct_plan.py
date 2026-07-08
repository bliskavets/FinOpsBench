import argparse
from tools import (
    fetch_principal_payment_for_year,
    compare_numbers,
    convert_comparison_to_yes_no,
)


def main(output_path: str):
    """Compute whether principal payments in 2008 were greater than those in 2009.

    The logic follows three explicit reasoning hops, each delegated to an
    individual tool:
      1. Retrieve raw numbers for 2008 and 2009.
      2. Compare the two numeric values.
      3. Translate the symbolic comparison into the required yes/no answer.
    """
    # Hop 1 – fetch raw data
    amount_2008 = fetch_principal_payment_for_year("2008")
    amount_2009 = fetch_principal_payment_for_year("2009")

    # Hop 2 – compare numbers
    comparison_result = compare_numbers(amount_2008, amount_2009)

    # Hop 3 – convert to yes/no string expected by the evaluation harness
    answer = convert_comparison_to_yes_no(comparison_result)

    # Persist answer
    with open(output_path, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Determine if 2008 principal payments exceeded 2009 payments."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()
    main(args.output)
