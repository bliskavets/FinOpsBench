import argparse
import re

SCENARIO = """
|balance at october 31 2010|$ 1265843|
|additions|30717|
|other adjustments ( 1 )|-7274 ( 7274 )|
|balance at october 31 2011|$ 1289286|
|additions|687195|
|other adjustments ( 1 )|506|
|balance at october 31 2012|$ 1976987|
"""

def extract_amount(text: str, year: str) -> int:
    """Extract numeric amount (in thousands) for a given year from the scenario text."""
    # Find the line containing the balance for the specific year
    pattern = rf"balance at october 31 {year}.*?\$? *([-\d, ]+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find balance for {year}")
    # Remove everything except digits and minus sign
    raw_number = re.sub(r"[^\d-]", "", match.group(1))
    return int(raw_number)

def compute_net_change(text: str) -> int:
    start_balance = extract_amount(text, "2010")
    end_balance = extract_amount(text, "2011")
    return end_balance - start_balance

def main():
    parser = argparse.ArgumentParser(description="Compute net change in goodwill and intangible assets.")
    parser.add_argument("--output", required=True, help="Output file to write the answer to.")
    args = parser.parse_args()

    net_change = compute_net_change(SCENARIO)

    # Write the answer
    with open(args.output, "w") as f:
        f.write(str(net_change))

if __name__ == "__main__":
    main()
