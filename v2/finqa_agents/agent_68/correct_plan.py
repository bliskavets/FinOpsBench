import argparse
from tools import carrying_amount_millions, difference_in_millions

def compute_carrying_amount_change() -> int:
    """Compute the change in carrying amount reported on the consolidated balance sheet
    from 2007 to 2008.

    Returns
    -------
    int
        The difference (2008 amount minus 2007 amount) expressed in millions of dollars.
    """
    amount_2008 = carrying_amount_millions(2008)
    amount_2007 = carrying_amount_millions(2007)
    return difference_in_millions(amount_2008, amount_2007)


def main(output_path: str):
    change_value = compute_carrying_amount_change()
    # Write the numeric answer as a plain string
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(change_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Calculate the change in carrying amount reported on the consolidated balance sheet from 2007 to 2008 using provided tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the computed answer will be written.",
    )
    args = parser.parse_args()

    main(args.output)