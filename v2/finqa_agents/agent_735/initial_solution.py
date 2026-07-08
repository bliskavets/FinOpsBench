import argparse
import re

def parse_table_for_beginning_balances(scenario_text: str):
    """Extracts the numeric values that correspond to the beginning allowance balance
    from the markdown table embedded in the scenario text and returns them as
    a list of integers.
    """
    balances = []
    # Look for the line that starts with a vertical bar followed by the label
    pattern = re.compile(r"^\|\s*beginning allowance balance\s*\|(.*?)$", re.IGNORECASE)
    for line in scenario_text.splitlines():
        match = pattern.match(line.strip())
        if match:
            # We found the row; now split the remainder by '|'
            cells = match.group(1).split('|')
            for cell in cells:
                cell = cell.strip()
                # Remove dollar signs, commas, parentheses, and spaces
                cleaned = re.sub(r"[^0-9.-]", "", cell)
                if cleaned:
                    try:
                        balances.append(int(float(cleaned)))
                    except ValueError:
                        pass  # Skip anything that is not numeric
            break  # No need to continue once the desired row is processed
    return balances


def compute_greatest_beginning_allowance_balance():
    """Reads the scenario description (hard-coded for this initial solution),
    extracts the beginning allowance balance figures for each year, and
    returns the greatest value found as an integer.
    """
    scenario_text = """
notes to consolidated financial statements ( continued ) note 3 2014financial instruments ( continued ) accounts receivable trade receivables the company distributes its products through third-party distributors and resellers and directly to certain education , consumer , and commercial customers .
<snip>
----
Table:

||september 30 2006|september 24 2005|september 25 2004|
|-|-|-|-|
|beginning allowance balance|$ 46|$ 47|$ 49|
|charged to costs and expenses|17|8|3|
|deductions ( a )|-11 ( 11 )|-9 ( 9 )|-5 ( 5 )|
|ending allowance balance|$ 52|$ 46|$ 47|
----
(a) represents amounts written off against the allowance , net of recoveries .
    """
    balances = parse_table_for_beginning_balances(scenario_text)
    if not balances:
        raise ValueError("Could not find any beginning allowance balances in the scenario text.")
    return max(balances)


def main():
    parser = argparse.ArgumentParser(description="Compute the greatest beginning allowance balance from the scenario text.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    greatest_balance = compute_greatest_beginning_allowance_balance()

    with open(args.output, "w") as f:
        # The required answer should be presented as a plain string (no extra formatting)
        f.write(str(greatest_balance))


if __name__ == "__main__":
    main()
