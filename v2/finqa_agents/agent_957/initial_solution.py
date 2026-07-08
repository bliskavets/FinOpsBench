import re
import argparse
import json

def extract_net_income_2003(text: str) -> float:
    """Extract net income for 2003 (in millions) from scenario description text."""
    # Look for patterns like "net income of $ 7.9 million in 2003" (allow optional spaces)
    pattern = re.compile(r"net\s+income\s+(?:of)?\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million[^0-9]+2003", re.IGNORECASE)
    matches = pattern.findall(text)
    if not matches:
        raise ValueError("Could not find net income for 2003 in the text")
    # There may be multiple matches; choose the first one that seems reasonable (<1000)
    for m in matches:
        value = float(m)
        if value < 1000:  # sanity check
            return value
    raise ValueError("No suitable net income amount found")

def extract_net_revenue_2003(table: str) -> float:
    """Extract 2003 net revenue (in millions) from the markdown table string."""
    # Find the line that starts with |2003 net revenue|
    lines = table.splitlines()
    for line in lines:
        # Remove leading/trailing spaces
        line_strip = line.strip()
        if line_strip.startswith('|2003 net revenue'):
            # The number is after the first pipe, may include $ and spaces and commas
            parts = line_strip.split('|')
            if len(parts) < 3:
                continue
            num_str = parts[2]  # should be something like "$ 208.3"
            # Remove $ , and spaces
            num_clean = num_str.replace('$', '').replace(',', '').strip()
            try:
                return float(num_clean)
            except ValueError:
                pass
    raise ValueError("Could not find 2003 net revenue in the table")

def compute_percentage(net_income: float, net_revenue: float) -> float:
    """Return percentage value (two decimal precision)"""
    return (net_income / net_revenue) * 100

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Provided scenario description and table (as in the prompt)
    scenario_text = (
        "entergy new orleans , inc .\n"
        "management's financial discussion and analysis results of operations net income ( loss ) 2004 compared to 2003 net income increased $ 20.2 million primarily due to higher net revenue .\n"
        "2003 compared to 2002 entergy new orleans had net income of $ 7.9 million in 2003 compared to a net loss in 2002 .\n"
        "the increase was due to higher net revenue and lower interest expense , partially offset by higher other operation and maintenance expenses and depreciation and amortization expenses .\n"
        "net revenue 2004 compared to 2003 net revenue , which is entergy new orleans' measure of gross margin , consists of operating revenues net of : 1 ) fuel , fuel-related , and purchased power expenses and 2 ) other regulatory credits .\n"
        "following is an analysis of the change in net revenue comparing 2004 to 2003. ."
    )

    table_md = (
        "||( in millions )|\n"
        "|-|-|\n"
        "|2003 net revenue|$ 208.3|\n"
        "|base rates|10.6|\n"
        "|volume/weather|8.3|\n"
        "|2004 deferrals|7.5|\n"
        "|price applied to unbilled electric sales|3.7|\n"
        "|other|0.6|\n"
        "|2004 net revenue|$ 239.0|"
    )

    net_income_2003 = extract_net_income_2003(scenario_text)
    net_revenue_2003 = extract_net_revenue_2003(table_md)

    percentage = compute_percentage(net_income_2003, net_revenue_2003)

    answer = f"{percentage:.2f}%"

    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()
