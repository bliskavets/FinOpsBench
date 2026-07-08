import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute net change in unrecognized tax benefits balance from 2007 to 2008")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # Values extracted from the reconciliation table found in the scenario description
    balance_2007 = 3760  # Balance at June 1, 2007 (in thousands of dollars)
    balance_2008 = 3713  # Balance at May 31, 2008 (in thousands of dollars)

    # Net change is 2008 ending balance minus 2007 beginning balance
    net_change = balance_2008 - balance_2007  # Result will be negative if the balance decreased

    # The task expects the result in millions? No, the table states values are already in thousands, so keep as-is
    # The expected answer in the example is "-47" (thousand dollars)

    answer = str(net_change)

    # Write the answer to the output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()