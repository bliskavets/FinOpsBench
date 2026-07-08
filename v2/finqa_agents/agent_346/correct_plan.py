import argparse
from tools import (
    get_gross_unpaid_loss_reserve,
    get_net_unpaid_loss_reserve,
    get_net_losses_incurred,
    convert_millions_to_billions,
    add_numbers,
    divide_numbers,
    multiply_by_100,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step-1: fetch raw financial figures via tools
    gross_bil = get_gross_unpaid_loss_reserve(2009)  # billions
    net_bil = get_net_unpaid_loss_reserve(2009)      # billions
    net_losses_mil = get_net_losses_incurred(2009)   # millions

    # Step-2: convert, aggregate and compute percentage through multi-hop tool calls
    net_losses_bil = convert_millions_to_billions(net_losses_mil)  # billions
    total_reserve = add_numbers(gross_bil, net_bil)               # billions
    ratio = divide_numbers(net_losses_bil, total_reserve)         # fraction
    percent_value = multiply_by_100(ratio)                        # percentage

    # Step-3: round to nearest whole percent as in reference answer
    answer = str(round(percent_value))

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
