import re
import argparse
import json

def extract_numeric(value_str: str) -> float:
    """Convert a string like '$ 2.5' to float 2.5"""
    value_str = value_str.strip()
    # remove $ and commas
    value_str = value_str.replace("$", "").replace(",", "").strip()
    try:
        return float(value_str)
    except ValueError:
        # if something goes wrong raise meaningful error
        raise ValueError(f"Cannot convert {value_str} to float")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Table from the scenario description (we embed it literally to replicate parsing logic)
    table = """
|in billions of dollars|aggregate cost|fair value|level 2|level 3|
|-|-|-|-|-|
|december 31 2010|$ 3.1|$ 2.5|$ 0.7|$ 1.8|
|december 31 2009|$ 2.5|$ 1.6|$ 0.3|$ 1.3|
"""

    fair_values = {}

    for line in table.splitlines():
        line = line.strip()
        # consider only data rows that start with '|december'
        if line.lower().startswith("|december"):
            # split by '|', remove first and last empty elements if they exist
            parts = [p.strip() for p in line.split('|') if p.strip() != ""]
            if len(parts) < 3:
                continue  # malformed line, skip
            date_label = parts[0].lower()
            fair_value_str = parts[2]
            fair_values[date_label] = extract_numeric(fair_value_str)

    # We expect to have both 2009 and 2010 entries.
    fv_2010 = fair_values.get("december 31 2010")
    fv_2009 = fair_values.get("december 31 2009")

    if fv_2010 is None or fv_2009 is None:
        raise ValueError("Required data not found in table for fair values.")

    growth_rate = (fv_2010 - fv_2009) / fv_2009 * 100  # percentage

    # Format growth rate with up to two decimal places while preserving trailing zeros like 56.25%.
    answer = f"{growth_rate:.2f}%".rstrip('0').rstrip('.') + '%'

    # write answer to output
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
