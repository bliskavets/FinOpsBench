import argparse
from tools_augmented import (
    list_reserve_components,
    list_quarterly_net_losses,
    sum_numbers,
    convert_millions_to_billions,
    add,
    divide,
    multiply,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Obtain reserve amounts (billions) broken into components
    # ------------------------------------------------------------------
    gross_components_2009 = list_reserve_components(2009, "gross")  # list[float] in billions
    net_components_2009 = list_reserve_components(2009, "net")      # list[float] in billions

    gross_bil_2009 = sum_numbers(gross_components_2009)  # total gross reserves (billions)
    net_bil_2009 = sum_numbers(net_components_2009)      # total net reserves (billions)

    # ------------------------------------------------------------------
    # 2. Obtain quarterly net losses incurred (millions) and aggregate
    # ------------------------------------------------------------------
    quarterly_losses_mil_2009 = list_quarterly_net_losses(2009)  # list[float] in millions
    annual_net_losses_mil_2009 = sum_numbers(quarterly_losses_mil_2009)

    # Convert annual net losses to billions
    annual_net_losses_bil_2009 = convert_millions_to_billions(annual_net_losses_mil_2009)

    # ------------------------------------------------------------------
    # 3. Compute percentage of net losses relative to sum of gross + net reserves
    # ------------------------------------------------------------------
    total_reserves_bil_2009 = add(gross_bil_2009, net_bil_2009)  # billions

    ratio = divide(annual_net_losses_bil_2009, total_reserves_bil_2009)  # fraction
    percentage = multiply(ratio, 100)  # convert to percent

    answer = str(round(percentage))

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
