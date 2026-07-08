import argparse
import re

# Initial solution computes net foreign exchange rate in 2015 (in millions) from the scenario text
# by extracting the 2015 adverse and positive impacts and calculating their net.

def extract_numbers_from_row(row_text: str):
    """Given a cell text such as "$ -254 ( 254 )" or "$ 273", return the first signed integer number."""
    match = re.search(r'[-]?\d+', row_text.replace(',', ''))
    if not match:
        raise ValueError(f"No number found in cell: {row_text}")
    return int(match.group())


def compute_net_fx_impact_2015(scenario: str) -> int:
    """Parse the scenario string and compute net FX impact for 2015 (positive - adverse)."""
    # Locate the table row for foreign exchange rates
    pattern = re.compile(r"\|\s*foreign exchange rates\s*\|([^\n]+)")
    row_match = pattern.search(scenario)
    if not row_match:
        raise ValueError("Foreign exchange rates row not found in scenario text")

    # Entire row after the first column
    full_row = row_match.group(1)
    # Split remaining cells by '|'
    cells = [c.strip() for c in full_row.split('|') if c.strip()]
    if len(cells) < 3:
        raise ValueError("Unexpected table format for FX row")

    # According to the header, the first cell after the row label is adverse 2015, third is positive 2015
    adverse_2015_cell = cells[0]
    positive_2015_cell = cells[2]

    adverse_2015 = abs(extract_numbers_from_row(adverse_2015_cell))  # ensure positive magnitude
    positive_2015 = extract_numbers_from_row(positive_2015_cell)

    # Net = positive - adverse (both magnitudes)
    net_2015 = positive_2015 - adverse_2015
    return net_2015


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file to write answer')
    args = parser.parse_args()

    # Scenario text provided (without the data table being explicitly accessible elsewhere)
    scenario_text = """
commodity prices risk : the company manages commodity price risks through negotiated supply contracts , price protection agreements and forward contracts .
3m used commodity price swaps as cash flow hedges of forecasted commodity transactions to manage price volatility , but discontinued this practice in the first quarter of 2015 .
the related mark-to-market gain or loss on qualifying hedges was included in other comprehensive income to the extent effective , and reclassified into cost of sales in the period during which the hedged transaction affected earnings .
value at risk : the value at risk analysis is performed annually to assess the company 2019s sensitivity to changes in currency rates , interest rates , and commodity prices .
a monte carlo simulation technique was used to test the impact on after-tax earnings related to financial instruments ( primarily debt ) , derivatives and underlying exposures outstanding at december 31 , 2015 .
the model ( third-party bank dataset ) used a 95 percent confidence level over a 12-month time horizon .
 the exposure to changes in currency rates model used 18 currencies , interest rates related to three currencies , and commodity prices related to five commodities .
this model does not purport to represent what actually will be experienced by the company .
this model does not include certain hedge transactions , because the company believes their inclusion would not materially impact the results .
the risk of loss or benefit associated with exchange rates was higher in 2015 due to a greater mix of floating rate debt and a rising interest rate environment in the u.s .
interest rate volatility increased in 2015 , based on a higher mix of floating rate debt and the use of forward rates .
the following table summarizes the possible adverse and positive impacts to after-tax earnings related to these exposures .
adverse impact on after-tax positive impact on after-tax earnings earnings .

----
Table:

|( millions )|adverse impact on after-tax earnings 2015|adverse impact on after-tax earnings 2014|adverse impact on after-tax earnings 2015|2014|
|-|-|-|-|-|
|foreign exchange rates|$ -254 ( 254 )|$ -164 ( 164 )|$ 273|$ 173|
|interest rates|-13 ( 13 )|-4 ( 4 )|9|3|
|commodity prices|-1 ( 1 )|-1 ( 1 )|1|1|
----
"""

    net_fx_2015 = compute_net_fx_impact_2015(scenario_text)

    # write result
    with open(args.output, 'w') as f:
        f.write(str(net_fx_2015))

if __name__ == '__main__':
    main()