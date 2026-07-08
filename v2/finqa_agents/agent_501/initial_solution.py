import argparse
import re

# The raw markdown table containing 2006 financial data
TABLE_MD = """
||2006|
|-|-|
|net revenue|$ 524340|
|net income|28649|
|net income per share 2014basic|$ 0.55|
|net income per share 2014assuming dilution|$ 0.33|
"""


def parse_markdown_table(md: str) -> dict:
    """Very small markdown table parser that returns a dict of {row_header: value}"""
    rows = {}
    for line in md.strip().splitlines():
        line = line.strip()
        # Data rows start with a single '|', have two data cells, and are not the separator row "|-|-|"
        if re.match(r"^\|[^|].*\|[^|].*\|$", line):
            # remove leading/trailing |
            cells = line[1:-1].split("|")
            if len(cells) >= 2:
                header = cells[0].strip().lower()
                value = cells[1].strip()
                rows[header] = value
    return rows


def clean_number(s: str) -> float:
    """Converts strings like '$ 524340' or '28649' into float"""
    s = s.replace("$", "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        # If there are parentheses for negative numbers
        s = s.replace("(", "-").replace(")", "")
        return float(s)


def compute_net_profit_margin(net_income: float, net_revenue: float) -> float:
    """Returns profit margin as a percentage (e.g., 5.5 for 5.5%)"""
    if net_revenue == 0:
        raise ValueError("Net revenue cannot be zero when computing margin.")
    margin = (net_income / net_revenue) * 100
    # Round to one decimal just like the expected answer format
    return round(margin, 1)


def main(output_path: str):
    table_dict = parse_markdown_table(TABLE_MD)

    # Extract needed numbers
    net_revenue_raw = table_dict.get("net revenue")
    net_income_raw = table_dict.get("net income")

    if net_revenue_raw is None or net_income_raw is None:
        raise KeyError("Required financial fields are missing from the table.")

    net_revenue = clean_number(net_revenue_raw)
    net_income = clean_number(net_income_raw)

    margin = compute_net_profit_margin(net_income, net_revenue)
    answer = f"{margin}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute net profit margin for 2006 (pro-forma).")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
