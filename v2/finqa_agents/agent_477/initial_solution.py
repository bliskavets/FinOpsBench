import re, argparse, textwrap, sys

def extract_total_year_shares(text: str) -> int:
    """Extract the total shares repurchased during the year from the scenario
    Example chunk: "we repurchased 57669746 shares of our common stock"""    
    match = re.search(r"repurchased\s+([0-9]{1,3}(?:,[0-9]{3})*|\d+)\s+shares", text, re.IGNORECASE)
    if not match:
        raise ValueError("Could not find total repurchased shares in scenario text")
    number_str = match.group(1).replace(',', '')
    return int(number_str)


def extract_q4_shares(table: str) -> int:
    """Extract the total number of shares purchased in the fourth quarter from the
    table.  We rely on the row that starts with "total" (the table total for Q4)."""
    # Find the line that starts with |total|
    for line in table.splitlines():
        line = line.strip()
        if line.lower().startswith('|total'):
            # remove leading and trailing |
            cells = [c.strip() for c in line.strip('|').split('|')]
            if len(cells) < 2:
                raise ValueError("Malformed table line for Q4 total")
            q4_shares_str = cells[1].replace(',', '').strip()
            # safeguard: only digits
            q4_shares_str = re.sub(r'[^0-9]', '', q4_shares_str)
            return int(q4_shares_str)
    raise ValueError("Total Q4 row not found in table")


def compute_percentage(part: int, whole: int) -> float:
    return (part / whole) * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    scenario_text = textwrap.dedent(
        """
        purchases of equity securities 2013 during 2018 , we repurchased 57669746 shares of our common stock at an average price of $ 143.70 .
        the following table presents common stock repurchases during each month for the fourth quarter of 2018 : period total number of shares purchased [a] average price paid per share total number of shares purchased as part of a publicly announced plan or program [b] maximum number of shares remaining under the plan or program [b] .
        """
    )

    table_text = textwrap.dedent(
        """
        |period|total number of shares purchased [a]|average price paid per share|total number of shares purchased as part of a publicly announcedplan or program [b]|maximum number of shares remaining under the plan or program [b]|
        |-|-|-|-|-|
        |oct . 1 through oct . 31|6091605|$ 158.20|6087727|32831024|
        |nov . 1 through nov . 30|3408467|147.91|3402190|29428834|
        |dec . 1 through dec . 31|3007951|148.40|3000715|26428119|
        |total|12508023|$ 153.04|12490632|n/a|
        """
    )

    total_year_shares = extract_total_year_shares(scenario_text)
    q4_shares = extract_q4_shares(table_text)

    percent = compute_percentage(q4_shares, total_year_shares)
    answer = f"{percent:.1f}%"

    # Write answer to output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()