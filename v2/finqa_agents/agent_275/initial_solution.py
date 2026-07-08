import re, json, argparse, sys, textwrap

def extract_dollar_number(s: str):
    """Convert strings like '$ 278', '278', '-23 ( 23 )', '$ 230' into float.
    We only take the first signed/unsigned number we see and treat parentheses as negatives.
    """
    # remove commas
    s = s.replace(',', '')
    # look for (number) pattern which indicates negative
    paren_match = re.search(r'\(([-\d\.]+)\)', s)
    if paren_match:
        return -float(paren_match.group(1))
    # normal number possibly with leading currency symbol or sign
    num_match = re.search(r'([-]?\d+\.?\d*)', s)
    if num_match:
        return float(num_match.group(1))
    raise ValueError(f"Could not extract number from {s}")


def find_level3_balances(text: str):
    """Find the beginning and ending balances for level 3 in 2018."""
    # The portion with the table is between ---- markers but we can just search lines containing
    # specific keywords.
    jan_pattern = re.compile(r"balance as of january 1 2018.*?\|\s*\$?\s*([\d\$,\(\)\s-]+)", re.IGNORECASE)
    dec_pattern = re.compile(r"balance as of december 31 2018.*?\|\s*\$?\s*([\d\$,\(\)\s-]+)", re.IGNORECASE)

    jan_match = jan_pattern.search(text)
    dec_match = dec_pattern.search(text)

    if not jan_match or not dec_match:
        # fallback: maybe the table lines are not using pipe but textual lines
        jan_match = re.search(r"balance as of january 1 2018[^\d\-\(]*([\-\$\d,\(\)\s]+)", text, re.IGNORECASE)
        dec_match = re.search(r"balance as of december 31 2018[^\d\-\(]*([\-\$\d,\(\)\s]+)", text, re.IGNORECASE)

    if not jan_match or not dec_match:
        raise ValueError("Could not find balances for level 3 2018")

    jan_val = extract_dollar_number(jan_match.group(1))
    dec_val = extract_dollar_number(dec_match.group(1))
    return jan_val, dec_val


def compute_percentage_change(start: float, end: float) -> float:
    return ((end - start) / start) * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    scenario_text = textwrap.dedent("""
    asset category target allocation total quoted prices in active markets for identical assets ( level 1 ) significant observable inputs ( level 2 ) significant unobservable inputs .

    ----
    Table:

    ||level 3|
    |-|-|
    |balance as of january 1 2018|$ 278|
    |actual return on assets|-23 ( 23 )|
    |purchases issuances and settlements net|-25 ( 25 )|
    |balance as of december 31 2018|$ 230|
    ----

    balance as of january 1 , 2017 .
    .
    .
    .
    .
    $ 140 actual return on assets .
    .
    .
    2 purchases , issuances and settlements , net .
    136 balance as of december 31 , 2017 .
    $ 278 the company 2019s postretirement benefit plans have different levels of funded status and the assets are held under various trusts .
    """)

    start_val, end_val = find_level3_balances(scenario_text)
    pct_change = compute_percentage_change(start_val, end_val)

    # round to one decimal place as in answer formatting
    answer = f"{pct_change:.1f}%" if pct_change % 1 else f"{int(pct_change)}%"

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == '__main__':
    main()