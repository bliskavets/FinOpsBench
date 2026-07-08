import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The scenario text says:
    # "Entergy Arkansas's receivables from or (payables to) the money pool were as follows as of December 31 for each of the following years."
    # The accompanying table (amounts in thousands) is:
    # Year : Balance (parentheses denote a payable / negative amount)
    # 2016 : ($ 51,232)
    # 2015 : ($ 52,742)
    # 2014 : $ 2,218
    # 2013 : $ 17,531
    #
    # Question: "how is cash flow of entergy arkansas affected by the change in balance of money pool from 2015 to 2016?"
    #
    # Accounting logic:
    # A decrease in a payable (or an increase in a receivable) is a USE of cash; an increase in a payable is a SOURCE of cash.
    # The balances are negative (payables). Moving from -52,742 to -51,232 means the payable decreased by 1,510 (thousand), so cash is USED: -1,510.

    balances_thousands = {
        2016: -51232,
        2015: -52742,
    }

    change_thousands = balances_thousands[2016] - balances_thousands[2015]  # +1,510
    # Cash-flow effect is the opposite sign of the change in the balance sheet account
    cash_flow_effect_thousands = -change_thousands  # -1,510

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(cash_flow_effect_thousands))

if __name__ == "__main__":
    main()
