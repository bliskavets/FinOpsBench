import argparse, re, json, math, textwrap

def extract_customer_intangible_value(table_text: str) -> float:
    """Extract the numeric value for customer-related intangible assets (in thousands)."""
    pattern = r"\|customer-related intangible assets\|\$?\s*([0-9,\.]+)"
    m = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not m:
        raise ValueError("Customer-related intangible assets value not found in table text")
    value = float(m.group(1).replace(',', ''))
    return value


def extract_amortization_period(scenario_text: str) -> int:
    """Extract the amortization period (years) for customer-related intangible assets."""
    # Example sentence: "the customer-related intangible assets have amortization periods of 11 years ."
    pattern = r"customer-related intangible assets have amortization periods of (\d+) year"
    m = re.search(pattern, scenario_text, flags=re.IGNORECASE)
    if not m:
        raise ValueError("Amortization period for customer-related intangible assets not found in scenario text")
    return int(m.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer text")
    args = parser.parse_args()

    # Provided scenario description (truncated to what we need)
    scenario_text = textwrap.dedent("""
    notes to consolidated financial statements 2014 ( continued ) owns the remaining 44% ( 44 % ) .
    we purchased our share of gpap philippines for $ 10.9 million .
    the purpose of this acquisition was to expand our presence in the asia-pacific market .
    this business acquisition was not significant to our consolidated financial statements and accordingly , we have not provided pro forma information relating to this acquisition .
    the following table summarizes the preliminary purchase price allocation ( in thousands ) : .
    |goodwill|$ 6286|
    |customer-related intangible assets|3248|
    |contract-based intangible assets|952|
    |trademark|224|
    |property and equipment|300|
    |total assets acquired|11010|
    |minority interest in equity of subsidiary ( at historical cost )|-132 ( 132 )|
    |net assets acquired|$ 10878|
    all of the goodwill associated with the acquisition is non-deductible for tax purposes .
    the customer-related intangible assets have amortization periods of 11 years .
    """)

    # Separate table part so that extraction is cleaner
    table_text = """
    |goodwill|$ 6286|
    |customer-related intangible assets|3248|
    |contract-based intangible assets|952|
    |trademark|224|
    |property and equipment|300|
    |total assets acquired|11010|
    |minority interest in equity of subsidiary ( at historical cost )|-132 ( 132 )|
    |net assets acquired|$ 10878|
    """

    value_thousands = extract_customer_intangible_value(table_text)
    years = extract_amortization_period(scenario_text)

    yearly_amortization = value_thousands / years  # already in thousands
    # Round to one decimal place to match expected format 295.3
    yearly_amortization_rounded = round(yearly_amortization, 1)

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(str(yearly_amortization_rounded))


if __name__ == "__main__":
    main()
