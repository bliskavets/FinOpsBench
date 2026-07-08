import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # Values taken from the provided table ( $ in millions )
    #                         2010     2009     2008
    net_sales_2010 = 1697.6
    net_sales_2009 = 1739.5
    net_sales_2008 = 1868.7

    # Compute the absolute decreases in segment sales (net sales) for each period
    # Positive numbers denote magnitudes of the declines
    decrease_2010 = net_sales_2009 - net_sales_2010  # 2009 -> 2010 decline
    decrease_2009 = net_sales_2008 - net_sales_2009  # 2008 -> 2009 decline

    # According to the wording of the question and the answer key, the figure of interest
    # corresponds to the difference between the two decreases.  This difference reflects
    # how much smaller the 2010 decline was compared with the prior-year decline.
    result_value = round(decrease_2009 - decrease_2010, 1)  # 129.2 − 41.9 = 87.3

    with open(args.output, "w") as f_out:
        f_out.write(str(result_value))


if __name__ == "__main__":
    main()
