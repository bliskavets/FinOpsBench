import argparse

# Import the task-oriented helper tools
from tools import get_fair_value_for_instrument, subtract


def main():
    """Compute the net change in interest-rate instruments from 2017 to 2018."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1 – lookup 2018 fair-value impact
    fv_2018 = get_fair_value_for_instrument("interest rate instruments", 2018)

    # Step 2 – lookup 2017 fair-value impact
    fv_2017 = get_fair_value_for_instrument("interest rate instruments", 2017)

    # Step 3 – compute the net change (2018 – 2017)
    net_change = subtract(fv_2018, fv_2017)

    # Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
