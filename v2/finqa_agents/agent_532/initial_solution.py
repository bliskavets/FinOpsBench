import argparse
import re

SCENARIO_TEXT = """
five-year performance comparison 2013 the following graph provides an indicator of cumulative total shareholder returns for the corporation as compared to the peer group index ( described above ) , the dow jones , and the s&p 500 .
... [TEXT TRUNCATED FOR BREVITY IN THIS CONSTANT; FULL TEXT INCLUDED BELOW] ...
[a] total number of shares purchased during the quarter includes 228354 shares delivered or attested to upc by employees to pay stock option exercise prices , satisfy excess tax withholding obligations for stock option exercises or vesting of retention units , and pay withholding obligations for vesting of retention shares .
[b] on january 30 , 2007 , our board of directors authorized us to repurchase up to 20 million shares of our common stock through december 31 , 2009 .
"""

TABLE_TEXT = """
|period|totalnumber ofsharespurchased[a]|averagepricepaid pershare|total number of sharespurchased as part of apublicly announcedplan orprogram|maximum number ofshares that may yetbe purchased underthe plan orprogram[b]|
|-|-|-|-|-|
|oct . 1 through oct . 31|99782|$ 128.78|-|9774279|
|nov . 1 through nov . 30|540294|124.70|528000|9246279|
|dec . 1 through dec . 31|1986078|128.53|1869800|7376479|
|total|2626154|$ 127.75|2397800|n/a|
"""

def extract_employee_attested_shares(text: str) -> int:
    """Extract the integer that represents shares delivered or attested by employees."""
    # Look for pattern like "includes 228354 shares delivered or attested"
    pattern = re.compile(r"includes\s+([\d,]+)\s+shares\s+delivered\s+or\s+attested", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find employee attested shares in scenario text")
    number_str = match.group(1).replace(",", "")
    return int(number_str)

def extract_total_shares_purchased(table: str) -> int:
    """Extract the total number of shares purchased during the quarter from the 'total' row."""
    # Each row starts with '|'
    for line in table.splitlines():
        line = line.strip()
        if line.startswith('|total|'):
            # Split by '|', second element is the total shares purchased (remove empty leading '').
            parts = [p for p in line.split('|') if p]
            if len(parts) < 2:
                raise ValueError("Unexpected table format for total row")
            total_shares_str = parts[1].strip().replace(",", "")
            return int(total_shares_str)
    raise ValueError("Total row not found in table")

def calculate_percentage(part: int, whole: int, precision: int = 1) -> str:
    percentage = part / whole * 100
    # Round to given precision
    return f"{percentage:.{precision}f}%"

def main(output_path: str):
    employee_shares = extract_employee_attested_shares(SCENARIO_TEXT)
    total_shares = extract_total_shares_purchased(TABLE_TEXT)

    answer = calculate_percentage(employee_shares, total_shares, precision=1)

    with open(output_path, 'w') as f:
        f.write(answer)

def entrypoint():
    parser = argparse.ArgumentParser(description="Compute the percent of shares purchased that were attested by employees.")
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()
    main(args.output)

if __name__ == '__main__':
    entrypoint()