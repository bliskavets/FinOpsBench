import argparse
import re

SCENARIO_AND_TABLE = r"""
free cash flow conversion rate we believe this measure provides useful information to investors because it is important for assessing our efficiency in converting earnings to cash and returning cash to shareholders .
 the calculation of free cash flow conversion rate and net cash provided by operating activities conversion rate , its equivalent gaap measure , follows: .

----
Table:

|in millions|fiscal 2019|
|-|-|
|net earnings including earnings attributable to redeemable and noncontrolling interests asreported|$ 1786.2|
|net tax benefit ( a )|$ -7.2 ( 7.2 )|
|tax item ( a )|-72.9 ( 72.9 )|
|mark-to-marketeffects net of tax ( b )|27.7|
|acquisition integration costs net of tax ( c )|19.7|
|divestitures loss net of tax ( c )|16.4|
|restructuring charges net of tax ( d )|63.0|
|project-related costs net of tax ( d )|1.1|
|asset impairments net of tax ( d )|159.7|
|hyperinflationary accounting net of tax ( e )|3.2|
|investment valuation adjustments net of tax ( f )|-17.6 ( 17.6 )|
|legal recovery net of tax ( g )|-10.8 ( 10.8 )|
|cpw restructuring costs net of tax ( h )|11.1|
|adjusted net earnings including earnings attributable to redeemable and noncontrollinginterests|$ 1979.6|
|net cash provided by operating activities|$ 2807.0|
|purchases of land buildings and equipment|-537.6 ( 537.6 )|
|free cash flow|$ 2269.4|
|net cash provided by operating activities conversion rate|157% ( 157 % )|
|free cash flow conversion rate|115% ( 115 % )|
----
"""

def extract_number(pattern: str, text: str) -> float:
    """Utility to extract the first floating point number that appears after a pattern inside the markdown table."""
    match_line = None
    for line in text.splitlines():
        if re.search(pattern, line, flags=re.IGNORECASE):
            match_line = line
            break
    if match_line is None:
        raise ValueError(f"Pattern '{pattern}' not found in the provided text.")
    # find something that looks like a number (can include negative sign, commas, and decimals)
    num_match = re.search(r"-?\d+[\d,]*\.\d+", match_line)
    if not num_match:
        raise ValueError(f"No numeric value found for pattern '{pattern}'. Line content: {match_line}")
    # remove commas (if any) and convert to float
    return float(num_match.group(0).replace(",", ""))

def compute_percentage(net_earnings: float, operating_cash: float) -> str:
    percentage = (net_earnings / operating_cash) * 100
    # round to one decimal as in the expected answer 63.6%
    return f"{percentage:.1f}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file to write the answer")
    args = parser.parse_args()

    net_earnings = extract_number(r"net earnings.*asreported", SCENARIO_AND_TABLE)
    operating_cash = extract_number(r"net cash provided by operating activities\|", SCENARIO_AND_TABLE)

    answer = compute_percentage(net_earnings, operating_cash)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
