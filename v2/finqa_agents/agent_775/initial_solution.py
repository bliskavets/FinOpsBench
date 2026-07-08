import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of equity securities revenues in 2013 for Investing & Lending segment")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    # Values extracted from the provided financial table for the year ended December 2013
    equity_securities_revenue_2013 = 3930  # in millions
    total_net_revenues_2013 = 7018         # in millions

    # Calculate the percentage
    percentage = (equity_securities_revenue_2013 / total_net_revenues_2013) * 100
    # Round to the nearest whole number as percentages in reports are typically presented this way
    answer = f"{round(percentage)}%"

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()