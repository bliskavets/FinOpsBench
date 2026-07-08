import argparse, re, json, os, sys

def extract_fair_values(text: str):
    """Return the 2011 and 2010 fair values (integers, in millions) from the markdown table."""
    # Locate the markdown table line that starts with |fair value|
    pattern = re.compile(r"\|\s*fair value\s*\|\s*\$?\s*([0-9,]+)\s*\|\s*\$?\s*([0-9,]+)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate fair value row in the table.")
    val_2011 = int(match.group(1).replace(",", ""))
    val_2010 = int(match.group(2).replace(",", ""))
    return val_2011, val_2010


def compute_average(values):
    """Compute the arithmetic average of a list/tuple of numbers and round to nearest integer."""
    return round(sum(values) / len(values))


def main(output_path: str):
    # Full scenario text with embedded markdown table (trimmed for brevity aside from the table itself)
    scenario_text = """
    |dollars in millions|december 31 2011|december 312010|
    |-|-|-|
    |fair value|$ 647|$ 1033|
    |weighted-average life ( in years ) ( a )|3.6|5.8|
    |weighted-average constant prepayment rate ( a )|22.10% ( 22.10 % )|12.61% ( 12.61 % )|
    |weighted-average option adjusted spread|11.77% ( 11.77 % )|12.18% ( 12.18 % )|
    """

    # 1. Extract fair values for 2011 and 2010
    fair_2011, fair_2010 = extract_fair_values(scenario_text)

    # 2. Compute the average (in millions)
    average_value = compute_average([fair_2011, fair_2010])

    # 3. Write the answer to the designated output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(average_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute average MSR fair value for 2010 and 2011 from scenario text.")
    parser.add_argument("--output", required=True, help="Path to the output file where the result will be stored.")
    args = parser.parse_args()

    main(args.output)
