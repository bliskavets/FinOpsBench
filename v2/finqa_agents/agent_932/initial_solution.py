import argparse
import re


def extract_number(value_str):
    """Helper to convert monetary string like '$ 4916' into float 4916"""
    # Remove dollar sign, commas and whitespace
    value_str = value_str.replace("$", "").replace(",", "").strip()
    # Some values could include parenthesis for negative numbers
    value_str = value_str.replace("(", "-").replace(")", "")
    try:
        return float(value_str)
    except ValueError:
        raise ValueError(f"Cannot convert {value_str} to float")


def main(output_file):
    # Raw table text from scenario
    table_text = """
    |( millions )|december 31 2012 carrying value|december 31 2012 fair value|december 31 2012 carrying value|fair value|
    |-|-|-|-|-|
    |long-term debt excluding current portion|$ 4916|$ 5363|$ 4484|$ 5002|
    """

    # Regex to capture the row of interest and the numeric values
    pattern = re.compile(r"long-term debt excluding current portion\|\$?\s*([0-9,]+)\s*\|\$?\s*[0-9,]+\s*\|\$?\s*([0-9,]+)")
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Could not find the carrying values in the table text")

    carrying_2012_str, carrying_2011_str = match.groups()

    carrying_2012 = extract_number(carrying_2012_str)
    carrying_2011 = extract_number(carrying_2011_str)

    # Compute percentage difference relative to 2011 value
    diff = carrying_2012 - carrying_2011
    percentage_diff = (diff / carrying_2011) * 100

    # Round to two decimal places to match expected answer format
    answer = f"{percentage_diff:.2f}%"

    # Write to the specified output file
    with open(output_file, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()
    main(args.output)
