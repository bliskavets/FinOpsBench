import argparse
import re

def clean_number(text: str) -> float:
    """Convert a string like "$ 1472400" or "$ 0.52" to float"""
    # remove common characters: $ , spaces
    txt = text.replace("$", "").replace(",", "").strip()
    try:
        return float(txt)
    except ValueError:
        # try thousands indicator in parenthetical but here shouldn't fail
        raise


def extract_values_from_table():
    """Return net income (in the unit provided by the report – thousands) and EPS basic"""
    # The table is copied exactly from the disclosure for reproducibility.
    # A real-world agent would extract this from a database or PDF parser.
    table_raw = {
        "net revenue": "$ 1472400",
        "net income": "$ 62600",
        "net income per share 2014basic": "$ 0.52",
        "net income per share 2014assuming dilution": "$ 0.50",
    }

    net_income = clean_number(table_raw["net income"])  # in thousands of dollars
    eps_basic = clean_number(table_raw["net income per share 2014basic"])  # dollars per share
    return net_income, eps_basic


def compute_outstanding_shares():
    net_income, eps_basic = extract_values_from_table()
    # According to the footnote, monetary amounts are in thousands except per-share data.
    # Therefore net_income is expressed in thousands of dollars.
    # EPS is expressed in dollars per share.
    # The number of shares outstanding that yields this EPS is:
    # shares (in thousands) = net_income (in thousands $) / EPS ($)
    shares_thousands = net_income / eps_basic  # result will be in thousands of shares
    # Present to one decimal place as in the reference answer.
    return round(shares_thousands, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    result = compute_outstanding_shares()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()