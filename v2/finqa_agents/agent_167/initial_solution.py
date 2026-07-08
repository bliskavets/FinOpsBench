import argparse
import re

SCENARIO = r"""
management 2019s discussion and analysis of financial conditionand results of operations d u k e r e a l t y c o r p o r a t i o n 1 1 2 0 0 2 a n n u a l r e p o r t 2022 interest expense on the company 2019s secured debt decreased from $ 30.8 million in 2001 to $ 22.9 million in 2002 as the company paid off $ 13.5 million of secured debt throughout 2002 and experienced lower borrowings on its secured line of credit during 2002 compared to 2001 .
...
----
Table:

||2002|2001|
|-|-|-|
|gain on sales of depreciable properties|$ 4491|$ 45428|
|gain on land sales|4478|5080|
|impairment adjustment|-9379 ( 9379 )|-4800 ( 4800 )|
|total|$ -410 ( 410 )|$ 45708|
----
."""

def extract_impairment_values(text: str):
    """Parses the scenario text and returns (value_2002, value_2001) for impairment adjustment.
    The table line contains two numbers – one for 2002 and one for 2001.  Numbers can be
    negative and can include spaces/parentheses.  Only the absolute numeric magnitude is
    relevant for the ratio.
    """
    # Locate the row that starts with |impairment adjustment|
    pattern_row = re.compile(r"\|\s*impairment\s+adjustment\s*\|([^\|]+)\|([^\|]+)\|", re.IGNORECASE)
    match = pattern_row.search(text)
    if not match:
        raise ValueError("Impairment adjustment row not found in scenario text.")

    raw_2002, raw_2001 = match.group(1), match.group(2)

    def to_float(raw: str) -> float:
        # Remove anything that is not digit, dot or minus sign
        numbers = re.findall(r"-?\d+(?:\.\d+)?", raw)
        if not numbers:
            raise ValueError(f"No numeric value found in: {raw}")
        # The first (or the absolute) number is what we need.
        value = float(numbers[0])
        return abs(value)

    val_2002 = to_float(raw_2002)
    val_2001 = to_float(raw_2001)
    return val_2002, val_2001


def compute_ratio(value_2002: float, value_2001: float) -> float:
    """Computes ratio of 2002 impairment adjustment to 2001 adjustment rounded to 2 decimals."""
    if value_2001 == 0:
        raise ZeroDivisionError("Impairment adjustment for 2001 is zero, cannot compute ratio.")
    ratio = value_2002 / value_2001
    # Round to 2 decimals as per expected answer format
    return round(ratio, 2)


def main(output_path: str):
    val_2002, val_2001 = extract_impairment_values(SCENARIO)
    ratio = compute_ratio(val_2002, val_2001)
    with open(output_path, "w", encoding="utf-8") as f:
        # Convert to string without trailing zeros if not necessary (e.g., 1.95)
        f.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ratio of impairment adjustment (2002/2001).")
    parser.add_argument("--output", required=True, help="Path to the output file where answer will be written.")
    args = parser.parse_args()
    main(args.output)
