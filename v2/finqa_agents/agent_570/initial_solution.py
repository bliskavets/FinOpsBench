import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute net change in net revenue from 2009 to 2010.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # Values extracted from the provided financial table in the scenario description.
    # 2009 net revenue: $4,694 million
    # 2010 net revenue: $5,051 million
    revenue_2009 = 4694
    revenue_2010 = 5051

    # Calculate the net change.
    net_change = revenue_2010 - revenue_2009

    # Write the answer as a string to the specified output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()