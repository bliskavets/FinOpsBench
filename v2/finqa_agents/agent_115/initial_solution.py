import argparse
import re

# Scenario description text (excerpt relevant to charges)
SCENARIO_TEXT = (
    "the company has modified certain option awards to revise vesting and exercise terms "
    "for certain terminated employees and recognized charges of $ 7.0 million , $ 3.0 million "
    "and $ 2.3 million for the years ended december 31 , 2005 , 2004 and 2003 , respectively ."
)


def extract_charges(text: str):
    """Extract the recognized charges for 2005 and 2004 from the scenario text.

    Returns
    -------
    tuple
        (charge_2005, charge_2004) as floats in millions.
    """
    # Regex to capture three monetary amounts that appear before the years 2005, 2004, 2003
    pattern = re.compile(
        r"recognized charges of \$\s*([\d\.]+)\s*million\s*,\s*\$\s*([\d\.]+)\s*million\s*and\s*\$\s*([\d\.]+)\s*million",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the recognized charges amounts in the scenario text.")

    charge_2005, charge_2004, _ = map(float, match.groups())  # In millions
    return charge_2005, charge_2004


def compute_ratio(charge_2005: float, charge_2004: float) -> str:
    """Compute ratio (2005 charge / 2004 charge) rounded to 2 decimal places and return as string."""
    if charge_2004 == 0:
        raise ZeroDivisionError("Charge for 2004 is zero; cannot compute ratio.")
    ratio = charge_2005 / charge_2004
    return f"{ratio:.2f}"


def main(output_path: str):
    charge_2005, charge_2004 = extract_charges(SCENARIO_TEXT)
    answer = compute_ratio(charge_2005, charge_2004)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ratio of recognized charges for 2005 and 2004.")
    parser.add_argument("--output", required=True, help="Path to output file to write the answer.")
    args = parser.parse_args()
    main(args.output)
