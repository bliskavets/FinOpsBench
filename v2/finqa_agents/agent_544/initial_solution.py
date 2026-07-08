import argparse
import re


def extract_numeric(text: str) -> float:
    """Remove commas, dollar signs and convert to float."""
    clean = text.replace(",", "").replace("$", "").strip()
    try:
        return float(clean)
    except ValueError:
        # In case there are stray characters (e.g., parenthesis)
        numbers = re.findall(r"[-+]?[0-9]*\.?[0-9]+", clean)
        if not numbers:
            raise ValueError(f"No numeric value found in: {text}")
        return float(numbers[0])


def extract_2010_value(scenario: str, row_keyword: str) -> float:
    """Find the 2010 column value for the row that contains *row_keyword*.

    Args:
        scenario: Full scenario text that contains the markdown table.
        row_keyword: Substring that uniquely identifies the desired row (case‐insensitive).

    Returns:
        Numeric value (float) in the 2010 column for that row.
    """
    # Regex matches the markdown table row, capturing the first number after the first pipe (2010 column)
    pattern = rf"\|[^\n]*?{row_keyword}[^\n]*?\|\s*\$?\s*([0-9,]+(?:\.[0-9]+)?)"
    match = re.search(pattern, scenario, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not locate row for keyword: {row_keyword}")
    return extract_numeric(match.group(1))


def main(output_path: str):
    # Embedded scenario excerpt that includes the table.
    scenario_text = """
    jpmorgan chase & co./2010 annual report 219 note 13 2013 securities financing activities jpmorgan chase enters into resale agreements , repurchase agreements , securities borrowed transactions and securities loaned transactions ( collectively , 201csecurities financing agree- ments 201d ) primarily to finance the firm 2019s inventory positions , ac- quire securities to cover short positions , accommodate customers 2019 financing needs , and settle other securities obligations .
    ----
    Table:

    |december 31 ( in millions )|2010|2009|
    |-|-|-|
    |securities purchased under resale agreements ( a )|$ 222302|$ 195328|
    |securities borrowed ( b )|123587|119630|
    |securities sold under repurchase agreements ( c )|$ 262722|$ 245692|
    |securities loaned|10592|7835|
    ----
    """

    borrowed_2010 = extract_2010_value(scenario_text, "securities borrowed")
    loaned_2010 = extract_2010_value(scenario_text, "securities loaned")

    ratio = borrowed_2010 / loaned_2010
    # Round to 2 decimal places as required (11.67)
    ratio_rounded = round(ratio, 2)

    with open(output_path, "w") as f:
        f.write(str(ratio_rounded))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute securities borrowed / securities loaned ratio for 2010")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    main(args.output)