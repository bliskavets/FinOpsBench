import argparse
import re

def extract_fee(pattern: str, text: str) -> float:
    """Extract the first floating number that follows the given pattern."""
    regex = re.compile(pattern, re.IGNORECASE | re.DOTALL)
    match = regex.search(text)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    # matched group should capture the numeric part
    return float(match.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file to write the answer")
    args = parser.parse_args()

    # Scenario description copied from prompt (without the table, table isn't needed here)
    scenario_text = """
    for the years ended december 31 , 2016 , 2015 and 2014 we earned management fees of $ 4.5 million , $ 6.8 million and $ 8.5 million , leasing fees of $ 2.4 million , $ 3.0 million and $ 3.4 million and construction and development fees of $ 8.0 million , $ 6.1 million and $ 5.8 million , respectively , from these companies , prior to elimination of our ownership percentage .
    """

    # Extract individual fee components for 2016
    mgmt_fee_2016 = extract_fee(r"management fees of \$\s*([\d\.]+)", scenario_text)
    leasing_fee_2016 = extract_fee(r"leasing fees of \$\s*([\d\.]+)", scenario_text)
    construction_fee_2016 = extract_fee(r"construction and development fees of \$\s*([\d\.]+)", scenario_text)

    total_fees_2016 = mgmt_fee_2016 + leasing_fee_2016 + construction_fee_2016

    # Write the answer as a string
    with open(args.output, "w") as f_out:
        # Ensure formatting matches the expected answer (one decimal place)
        f_out.write(f"{total_fees_2016:.1f}")

if __name__ == "__main__":
    main()
