import argparse
import json

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in net sales between 2003 and 2004.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # -------------------------------------------------
    # The scenario description (excerpt) tells us that
    # the following table represents results of operations
    # for years 2004 and 2003 (values are in millions):
    #
    # | ( in millions ) | 2004    | 2003    | change |
    # | net sales       | 1890.1  | 1735.5  | 154.6  |
    # -------------------------------------------------

    # We will represent the relevant fragment of the table in code
    financial_table = {
        "net sales": {
            2004: 1890.1,
            2003: 1735.5
        }
    }

    net_sales_2004 = financial_table["net sales"][2004]
    net_sales_2003 = financial_table["net sales"][2003]

    # Calculate the percentage change
    pct_change = ((net_sales_2004 - net_sales_2003) / net_sales_2003) * 100

    # The question expects the answer as a whole percentage value, e.g. "9%"
    pct_change_rounded = round(pct_change)  # nearest whole number
    answer = f"{pct_change_rounded}%"

    # Write answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()