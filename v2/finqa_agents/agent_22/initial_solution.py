import argparse
import re
import sys


def parse_net_derivative_liabilities(table_text: str):
    """Parse the values for net derivative liabilities in 2014 and 2013.

    The table is provided as a raw text string. We look for the row that starts
    with "net derivative liabilities under bilateral agreements" and then
    capture the two subsequent dollar amounts (for 2014 and 2013).
    """
    # Remove commas in numbers for simpler processing
    cleaned = table_text.replace(",", "")

    # Regex to capture two monetary amounts (could start with $ or be bare)
    pattern = re.compile(r"net derivative liabilities under bilateral agreements\s*\|?\s*\$?\s*(\d+)\s*\|\s*\$?\s*(\d+)", re.IGNORECASE)
    match = pattern.search(cleaned)
    if not match:
        raise ValueError("Could not locate net derivative liabilities row in the provided table text.")

    value_2014 = int(match.group(1))
    value_2013 = int(match.group(2))
    return value_2014, value_2013


def main(output_path: str):
    # Raw table text exactly as in the scenario (trimmed to the table section for clarity)
    table_text = (
        "|$ in millions|as of december 2014|as of december 2013|\n"
        "|-|-|-|\n"
        "|net derivative liabilities under bilateral agreements|$ 35764|$ 22176|\n"
        "|collateral posted|30824|18178|\n"
        "|additional collateral or termination payments for a one-notch downgrade|1072|911|\n"
        "|additional collateral or termination payments for a two-notch downgrade|2815|2989|"
    )

    value_2014, value_2013 = parse_net_derivative_liabilities(table_text)
    difference = value_2014 - value_2013  # 2014 minus 2013

    # Write the answer (in millions) as a string
    with open(output_path, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute change in net derivative liabilities (2014 vs 2013)")
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    try:
        main(args.output)
    except Exception as e:
        # Make sure any error causes a non-zero exit so the test harness can detect failure
        print(f"Error while computing answer: {e}", file=sys.stderr)
        sys.exit(1)