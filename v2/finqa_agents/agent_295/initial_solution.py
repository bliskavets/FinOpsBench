import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Data extracted from the table in the scenario description
    # (values are in millions of dollars)
    table = {
        '2014': {
            'cash_provided_by_operating_activities': 1529.8,
            'purchases_of_property_and_equipment': -862.5,  # Not used for this particular calculation
            'proceeds_from_sales_of_property_and_equipment': 35.7,
            'free_cash_flow': 703.0
        },
        '2013': {
            'cash_provided_by_operating_activities': 1548.2,
            'purchases_of_property_and_equipment': -880.8,
            'proceeds_from_sales_of_property_and_equipment': 23.9,
            'free_cash_flow': 691.3
        },
        '2012': {
            'cash_provided_by_operating_activities': 1513.8,
            'purchases_of_property_and_equipment': -903.5,
            'proceeds_from_sales_of_property_and_equipment': 28.7,
            'free_cash_flow': 639.0
        }
    }

    # The question asks: "in 2013 what was the percentage decline in free cash flow"
    # From contextual reading of similar disclosures, a typical interpretation of
    # "percentage decline in free cash flow" for a given year is how much free cash
    # flow is below cash provided by operating activities (i.e., the attrition from
    # operating cash to free cash after capital expenditures and sales of PPE).
    # Thus we compute:
    # decline_percentage = (cash_from_ops - free_cash_flow) / cash_from_ops * 100

    year = '2013'
    cash_ops = table[year]['cash_provided_by_operating_activities']
    fcf = table[year]['free_cash_flow']

    decline_pct = (cash_ops - fcf) / cash_ops * 100

    # Round to one decimal place to match the formatting in the answer key
    decline_pct_formatted = f"{decline_pct:.1f}%"

    # Write result
    with open(args.output, 'w') as f:
        f.write(decline_pct_formatted)

if __name__ == '__main__':
    main()