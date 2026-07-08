import argparse
import re

SCENARIO_TEXT = """
note 3 .
business combinations purchase combinations .
...
fiscal 2006 acquisitions sigma-c software ag ( sigma-c ) the company acquired sigma-c on august 16 , 2006 in an all-cash transaction .
reasons for the acquisition .
...
assets acquired .
The company performed a preliminary valuation and allocated the total purchase consideration to assets and liabilities .
The company acquired $ 6.0 million of intangible assets consisting of $ 3.9 million in existing technology , $ 1.9 million in customer relationships and $ 0.2 million in trade names to be amortized over five years .
"""

def extract_amount(pattern: str, text: str) -> float:
    """Helper to extract first monetary amount (in millions) matching the given regex pattern."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find amount with pattern: {pattern}")
    return float(match.group(1))

def compute_percentage(text: str) -> int:
    """Compute percentage of customer relationships within intangible assets rounded to whole percent."""
    # Extract total intangible assets value (in millions)
    total_pattern = r"\$\s*([\d\.]+)\s*million\s+of\s+intangible\s+assets"
    total_intangibles = extract_amount(total_pattern, text)

    # Extract customer relationships value (in millions)
    cust_pattern = r"\$\s*([\d\.]+)\s*million\s+in\s+customer\s+relationships"
    customer_value = extract_amount(cust_pattern, text)

    percentage = round(customer_value / total_intangibles * 100)
    return int(percentage)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of customer relationship intangible assets.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    percentage = compute_percentage(SCENARIO_TEXT)
    answer = f"{percentage}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
