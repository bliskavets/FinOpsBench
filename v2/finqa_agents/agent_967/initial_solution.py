import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path to write the answer')
    args = parser.parse_args()

    # Data extracted from the provided financial table in the scenario description
    # All values are in millions of dollars
    table = {
        2015: {
            'revenue': 3339,
            'operating_income_before_depr_amort': 1464,
        },
        2014: {
            'revenue': 2623,
            'operating_income_before_depr_amort': 1096,
        },
        2013: {
            'revenue': 2235,
            'operating_income_before_depr_amort': 943,
        }
    }

    # We are asked for the operating profit margin for 2014.
    # The scenario calls the metric “operating income before depreciation and amortization”.
    # Profit margin = operating income / revenue.
    year = 2014
    revenue_2014 = table[year]['revenue']
    operating_income_2014 = table[year]['operating_income_before_depr_amort']

    # Compute the margin percentage and round to the nearest whole percent as presented in the report (42%).
    margin = (operating_income_2014 / revenue_2014) * 100
    # Round to the nearest whole number (0 decimals)
    margin_rounded = round(margin)

    answer = f"{margin_rounded}%"

    # Write result
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()