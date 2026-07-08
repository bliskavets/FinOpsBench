import argparse
from tools_augmented import (
    list_fiscal_years,
    get_component_amount,
    compute_difference,
)


def main():
    """Compute the net change in the balance of unrecognized tax benefits
    from fiscal year 2006 to 2007 using the higher-fidelity tool set.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # Step 1 ─ discover which fiscal years are available (exploration phase)
    years_available = list_fiscal_years()
    if 2006 not in years_available or 2007 not in years_available:
        raise ValueError("Database does not contain required fiscal years 2006 and 2007.")

    # Step 2 ─ pull the *ending balance* component for each of the two years
    balance_2006 = get_component_amount(2006, "ending_balance")
    balance_2007 = get_component_amount(2007, "ending_balance")

    # Step 3 ─ compute the net change (end − start)
    net_change = compute_difference(balance_2006, balance_2007)

    # Step 4 ─ format the result succinctly (strip trailing zeros and dot)
    answer = (
        str(round(net_change, 1)).rstrip("0").rstrip(".")
        if net_change % 1 == 0
        else str(round(net_change, 1))
    )

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
