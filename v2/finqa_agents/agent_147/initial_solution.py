import argparse
import re

# We embed the relevant part of the disclosure into a list of dicts that
# mimics the table appearing in the footnote.  A real‐world script could
# extract this automatically with a HTML / PDF parser, but for the
# purposes of the synthetic environment we build the structured data
# directly.
TABLE = [
    {"period": "2008", "rent obligations": "$ 323.9", "sublease rental income": "$ -40.9 ( 40.9 )", "net rent": "$ 283.0"},
    {"period": "2009", "rent obligations": "300.9", "sublease rental income": "-37.5 ( 37.5 )", "net rent": "263.4"},
    {"period": "2010", "rent obligations": "267.7", "sublease rental income": "-31.0 ( 31.0 )", "net rent": "236.7"},
    {"period": "2011", "rent obligations": "233.7", "sublease rental income": "-25.7 ( 25.7 )", "net rent": "208.0"},
    {"period": "2012", "rent obligations": "197.9", "sublease rental income": "-20.2 ( 20.2 )", "net rent": "177.7"},
    {"period": "2013 and thereafter", "rent obligations": "871.0", "sublease rental income": "-33.1 ( 33.1 )", "net rent": "837.9"},
    {"period": "total", "rent obligations": "$ 2195.1", "sublease rental income": "$ -188.4 ( 188.4 )", "net rent": "$ 2006.7"},
]

def extract_numeric(value: str) -> float:
    """Extract the numeric (absolute) amount from the string.

    The source strings include currency symbols, minus signs and the
    parenthetical disclosure of the absolute amount, e.g.:
    "$ -40.9 ( 40.9 )"

    For our purposes we want the absolute amount that offsets the rent –
    that is the number inside the parenthesis if present, otherwise the
    first number encountered in the string.
    """
    # Remove commas, currency symbols and trim spaces
    cleaned = value.replace(",", "").replace("$", "").strip()

    # If the value contains parentheses, the absolute amount we need is
    # inside them.
    paren_match = re.search(r"\(([^)]+)\)", cleaned)
    if paren_match:
        cleaned_number = paren_match.group(1)
    else:
        # Otherwise grab the first signed/unsigned number in the string.
        num_match = re.search(r"[-+]?\d*\.?\d+", cleaned)
        if num_match is None:
            raise ValueError(f"No numeric value found in: {value}")
        cleaned_number = num_match.group(0)

    return float(cleaned_number)


def main(output_path: str):
    # Locate the 2008 row
    row_2008 = next(row for row in TABLE if row["period"] == "2008")

    rent_obligations = extract_numeric(row_2008["rent obligations"])
    sublease_income  = extract_numeric(row_2008["sublease rental income"])

    # Compute what portion of rent obligations will be covered by
    # sub-lease income.
    portion = sublease_income / rent_obligations  # fraction
    portion_percentage = round(portion * 100, 1)  # one-decimal-place as per 12.6%

    answer = f"{portion_percentage}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    main(args.output)