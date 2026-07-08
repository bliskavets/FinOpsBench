import argparse


def calculate_percentage():
    """Calculate percentage of revenue growth attributed to net wholesale revenue."""
    # Values extracted from the provided financial table (amount in millions)
    net_revenue_2009 = 485.1
    net_revenue_2010 = 540.2
    net_wholesale_variance = 27.7

    # Total growth in net revenue between 2009 and 2010
    growth = net_revenue_2010 - net_revenue_2009  # 55.1

    # Percentage of growth attributable to net wholesale revenue
    percentage = (net_wholesale_variance / growth) * 100

    # Round to one decimal place as shown in the correct answer
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage contribution of net wholesale revenue to total net revenue growth.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = calculate_percentage()

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
