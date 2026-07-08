import argparse
import re

def parse_number(value_str: str) -> float:
    """Convert a string like "$ -91.3 ( 91.3 )" or "$ 82.5" to a float.
    Parentheses around a number typically indicate the absolute value shown for reference;
    we only need the first numeric sign-bearing token for the calculation.
    """
    # Remove dollar signs and commas and parentheses
    cleaned = value_str.replace("$", "").replace(",", "")
    # Find the first signed/unsigned float in the string
    match = re.search(r"[-+]?[0-9]*\.?[0-9]+", cleaned)
    if not match:
        raise ValueError(f"Could not parse a number from '{value_str}'")
    return float(match.group())


def main(output_path: str):
    # Table extracted from the disclosure (values shown in millions)
    table = [
        {
            "year": 2018,
            "increase": "$ -91.3 ( 91.3 )",  # 10% increase in interest rates
            "decrease": "$ 82.5",            # 10% decrease in interest rates
        },
        {
            "year": 2017,
            "increase": "-20.2 ( 20.2 )",
            "decrease": "20.6",
        },
    ]

    # Locate 2018 row
    row_2018 = next(row for row in table if row["year"] == 2018)

    inc_value = parse_number(row_2018["increase"])
    dec_value = parse_number(row_2018["decrease"])

    # Compute ratio
    ratio = inc_value / dec_value

    # Round to one decimal as presented in the answer
    answer = f"{ratio:.1f}"

    # Write result
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required ratio for 2018.")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()
    main(args.output)