import argparse
import re

TABLE = """
|year ended december 31 ( in millions )|2013|2012|2011|
|-|-|-|-|
|hedges of loans and lending-related commitments|$ -142 ( 142 )|$ -163 ( 163 )|$ -32 ( 32 )|
|cva and hedges of cva|-130 ( 130 )|127|-769 ( 769 )|
|net gains/ ( losses )|$ -272 ( 272 )|$ -36 ( 36 )|$ -801 ( 801 )|
"""


def extract_value(row_name: str) -> float:
    """Extract the numeric 2013 value for the given row name from the markdown table."""
    pattern = rf"\|\s*{re.escape(row_name)}\s*\|([^|]+)\|"
    match = re.search(pattern, TABLE, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in the table.")
    raw_val = match.group(1).strip()
    # remove dollar signs, parentheses annotations and keep the leading sign and number before any space or parenthesis
    # Example raw_val: '$ -142 ( 142 )'
    # Goal: -142
    cleaned = re.sub(r"[,$]", "", raw_val)  # remove commas and dollar signs
    # take first numeric part with optional sign
    num_match = re.search(r"[-+]?\d+\.?\d*", cleaned)
    if not num_match:
        raise ValueError(f"Could not parse numeric value from '{raw_val}'.")
    return float(num_match.group(0))


def main(output_path: str):
    # Extract required values for 2013
    hedges_loans = extract_value("hedges of loans and lending-related commitments")
    cva_hedges = extract_value("cva and hedges of cva")

    # Compute total hedges (these are gains/losses; sign should cancel out)
    total = hedges_loans + cva_hedges

    # Calculate percentage share of CVA within total hedges
    percent = abs(cva_hedges) / abs(total) * 100

    # Round to nearest whole percent as shown in the expected answer
    rounded_percent = int(round(percent))
    answer = f"{rounded_percent}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for the CRA hedges percentage question.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    main(args.output)