import argparse
from tools_augmented import (
    fetch_yearly_beginning_balance,
    fetch_yearly_ending_balance,
    add_numbers,
    divide,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Gather the two figures we need: beginning-of-year and end-of-year
    #    balances for 2009.  We purposefully go through the yearly helpers
    #    instead of the low-level month-end table so that the solution stays
    #    multi-hop yet concise.
    # ------------------------------------------------------------------
    begin_2009 = fetch_yearly_beginning_balance(2009)  # 1194.0
    end_2009   = fetch_yearly_ending_balance(2009)     # 1195.0

    # ------------------------------------------------------------------
    # 2) Compute the arithmetic mean.
    #    We split the calculation in two hops intentionally:
    #       • add_numbers  → produces the sum
    #       • divide       → converts the sum into the average
    # ------------------------------------------------------------------
    total = add_numbers([begin_2009, end_2009])  # 2389.0
    average = divide(total, 2)                  # 1194.5

    # ------------------------------------------------------------------
    # 3) Persist answer with one-decimal precision as in reference answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(f"{average:.1f}")


if __name__ == "__main__":
    main()
