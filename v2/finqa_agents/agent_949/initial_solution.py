import argparse
import re


def parse_debt_maturities(table_text: str, years_to_consider):
    """Parses the table text and returns a dict {year: amount}"""
    debt_by_year = {}
    # A very permissive regex to capture a year followed by anything then a number possibly containing $ , and spaces
    pattern = re.compile(r"(\d{4})[^\d$]*\$?\s*([\d,]+)")
    for line in table_text.splitlines():
        match = pattern.search(line)
        if match:
            year, amount = match.groups()
            if year in years_to_consider:
                # Remove commas from the amount and convert to int
                debt_by_year[year] = int(amount.replace(",", ""))
    return debt_by_year


def compute_range(values):
    """Return max - min from iterable of ints"""
    return max(values) - min(values)


def main():
    parser = argparse.ArgumentParser(description="Compute the range of debt maturities for 2018-2020.")
    parser.add_argument("--output", required=True, help="Output file to write the answer to.")
    args = parser.parse_args()

    # Provided table as raw text extracted from the scenario (kept verbatim to force parsing logic)
    table_text = """
    |2016|$ 976|
    |-|-|
    |2017|2014|
    |2018|875|
    |2019|1100|
    |2020|414|
    |thereafter|9763|
    |total|$ 13128|
    """

    years = {"2018", "2019", "2020"}
    debt = parse_debt_maturities(table_text, years)

    if len(debt) != 3:
        raise ValueError("Failed to parse all required years from the table text")

    debt_range = compute_range(debt.values())

    # Write the result as a string (in millions)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(debt_range))


if __name__ == "__main__":
    main()