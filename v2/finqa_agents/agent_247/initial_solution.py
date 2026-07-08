import argparse
import re

def parse_risk_free_rates(text: str):
    """Return a dict {year: rate_float}"""
    # Locate the table row that begins with '|risk-free interest rate'
    pattern_row = re.compile(r"\|\s*risk[- ]free interest rate[^\n]*")
    m = pattern_row.search(text)
    if not m:
        raise ValueError("Risk-free interest rate row not found in scenario text")
    row = m.group(0)

    # The row is a pipe-separated line like
    # |risk-free interest rate|4.60|4.19|3.02|
    # Extract the numeric tokens after the first cell (we expect three numbers)
    cells = [c.strip() for c in row.split('|') if c.strip()]
    # cells[0] is the label, remaining correspond to 2006, 2005, 2004 (in this table ordering)
    rates = [float(re.findall(r"[0-9]*\.?[0-9]+", cell)[0]) for cell in cells[1:]]
    # Map to years according to table header order 2006, 2005, 2004
    return {2006: rates[0], 2005: rates[1], 2004: rates[2]}


def compute_percent_increase(start_rate: float, end_rate: float) -> float:
    """Compute percent increase from start_rate to end_rate."""
    return (end_rate - start_rate) / start_rate * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file to write the answer')
    args = parser.parse_args()

    # Scenario text with table (for initial solution we embed it directly)
    scenario_text = """
for the year ended december 31 , 2005 , we realized net losses of $ 1 million on sales of available-for- sale securities .
unrealized gains of $ 1 million were included in other comprehensive income at december 31 , 2004 , net of deferred taxes of less than $ 1 million , related to these sales .
for the year ended december 31 , 2004 , we realized net gains of $ 26 million on sales of available-for- sale securities .
unrealized gains of $ 11 million were included in other comprehensive income at december 31 , 2003 , net of deferred taxes of $ 7 million , related to these sales .
note 13 .
equity-based compensation the 2006 equity incentive plan was approved by shareholders in april 2006 , and 20000000 shares of common stock were approved for issuance for stock and stock-based awards , including stock options , stock appreciation rights , restricted stock , deferred stock and performance awards .
in addition , up to 8000000 shares from our 1997 equity incentive plan , that were available to issue or become available due to cancellations and forfeitures , may be awarded under the 2006 plan .
...
----
Table:

||2006|2005|2004|
|-|-|-|-|
|dividend yield|1.41% ( 1.41 % )|1.85% ( 1.85 % )|1.35% ( 1.35 % )|
|expected volatility|26.50|28.70|27.10|
|risk-free interest rate|4.60|4.19|3.02|
|expected option lives ( in years )|7.8|7.8|5.0|
----
...
"""

    rates = parse_risk_free_rates(scenario_text)
    percent_increase = compute_percent_increase(rates[2004], rates[2006])

    # Round to two decimal places as shown in the reference answer
    answer = f"{percent_increase:.2f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()