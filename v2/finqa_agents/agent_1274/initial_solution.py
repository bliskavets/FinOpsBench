import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute percent of net cash from operations retained as cash flow in 2013.")
    parser.add_argument("--output", required=True, help="Path to the output file that will contain the answer")
    args = parser.parse_args()

    # -------------------------------------------------------------
    # Data extracted from the provided scenario's financial table.
    # We purposely store the data programmatically instead of hard-coding
    # the final answer so that the computation logic is explicit and
    # verifiable.
    # -------------------------------------------------------------
    financial_table = {
        2013: {
            "net_cash_from_operations": 1807,  # in millions USD
            "cash_flow": 1170                 # in millions USD
        },
        2012: {
            "net_cash_from_operations": 1758,
            "cash_flow": 1225
        },
        2011: {
            "net_cash_from_operations": 1595,
            "cash_flow": 1001
        }
    }

    # Step-by-step computation for the year 2013
    year = 2013
    net_cash_ops = financial_table[year]["net_cash_from_operations"]
    cash_flow = financial_table[year]["cash_flow"]

    # Percent retained as cash flow = (cash_flow / net_cash_ops) * 100
    percent_retained = (cash_flow / net_cash_ops) * 100

    # Format to two decimal places with a percent sign as in the expected answer.
    answer = f"{percent_retained:.2f}%"

    # Write the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()