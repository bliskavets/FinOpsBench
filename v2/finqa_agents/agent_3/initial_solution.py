import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where answer will be written")
    args = parser.parse_args()

    # Data extracted from the table given in the scenario description.
    # All values are in millions (USD)
    cash_and_investments_table = {
        "available_for_sale_investments": {"dec_28_2013": 18086, "dec_29_2012": 14001},
        "cash": {"dec_28_2013": 854, "dec_29_2012": 593},
        "equity_method_investments": {"dec_28_2013": 1038, "dec_29_2012": 992},
        "loans_receivable": {"dec_28_2013": 1072, "dec_29_2012": 979},
        "non_marketable_cost_method_investments": {"dec_28_2013": 1270, "dec_29_2012": 1202},
        "reverse_repurchase_agreements": {"dec_28_2013": 800, "dec_29_2012": 2850},
        "trading_assets": {"dec_28_2013": 8441, "dec_29_2012": 5685},
        "total_cash_and_investments": {"dec_28_2013": 31561, "dec_29_2012": 26302},
    }

    # Extract the needed numbers for December 29, 2012
    available_for_sale_2012 = cash_and_investments_table["available_for_sale_investments"]["dec_29_2012"]
    total_cash_investments_2012 = cash_and_investments_table["total_cash_and_investments"]["dec_29_2012"]

    # Calculate the percentage
    percentage = available_for_sale_2012 / total_cash_investments_2012 * 100

    # The question asks for the percentage rounded to the nearest whole number followed by a percent sign.
    answer = f"{round(percentage)}%"

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()