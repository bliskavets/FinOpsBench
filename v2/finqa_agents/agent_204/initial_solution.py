import argparse

def calculate_net_change(balance_2009_end: int, balance_2008_end: int) -> int:
    """Return the net change between the two balances."""
    return balance_2009_end - balance_2008_end


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # Data extracted from the scenario's table (all values are already given in millions)
    repurchase_reserve_table = {
        2009: {
            "balance_end_of_year": 482,
        },
        2008: {
            "balance_end_of_year": 75,
        }
    }

    balance_2009_end = repurchase_reserve_table[2009]["balance_end_of_year"]
    balance_2008_end = repurchase_reserve_table[2008]["balance_end_of_year"]

    net_change = calculate_net_change(balance_2009_end, balance_2008_end)

    # Write result as string to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()