import argparse, re, sys, textwrap

def extract_value(text: str, year: str) -> float:
    """Extract the numeric value that corresponds to a given year in the table."""
    # Look for a line that contains the year (e.g., "december 31 2004")
    # and then capture the dollar amount that follows a '$'
    pattern = rf"december\s+31\s+{year}[^\n$]*\$\s*([0-9,]+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find value for year {year}")
    # Remove potential commas in numbers (for thousands separators)
    number_str = match.group(1).replace(',', '')
    return float(number_str)


def compute_ratio(text: str) -> str:
    value_2004 = extract_value(text, "2004")
    value_2005 = extract_value(text, "2005")
    ratio = value_2005 / value_2004
    # Round to one decimal as done in the provided answer (1.2)
    rounded_ratio = round(ratio, 1)
    # Convert to string without unnecessary trailing zeros (e.g., 1.0 -> "1.0", 1.2 -> "1.2")
    return str(rounded_ratio)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer.")
    args = parser.parse_args()

    # Scenario description including the embedded table
    scenario = textwrap.dedent("""
        certain options to purchase shares of devon 2019s common stock were excluded from the dilution calculations because the options were antidilutive .
        these excluded options totaled 2 million , 3 million and 0.2 million in 2007 , 2006 and 2005 , respectively .
        foreign currency translation adjustments the u.s .
        dollar is the functional currency for devon 2019s consolidated operations except its canadian subsidiaries , which use the canadian dollar as the functional currency .
        therefore , the assets and liabilities of devon 2019s canadian subsidiaries are translated into u.s .
        dollars based on the current exchange rate in effect at the balance sheet dates .
        canadian income and expenses are translated at average rates for the periods presented .
        translation adjustments have no effect on net income and are included in accumulated other comprehensive income in stockholders 2019 equity .
        the following table presents the balances of devon 2019s cumulative translation adjustments included in accumulated other comprehensive income ( in millions ) . .

        |december 31 2004|$ 1054|
        |-|-|
        |december 31 2005|$ 1216|
        |december 31 2006|$ 1219|
        |december 31 2007|$ 2566|
    """)

    answer = compute_ratio(scenario)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
