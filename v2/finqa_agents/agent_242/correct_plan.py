import argparse

# Import the public tools made available to agents
from tools import allowance_amount, compute_percentage, format_as_percentage


def main():
    parser = argparse.ArgumentParser(description="Compute the requested AFUDC percentage for 2015.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the individual allowance amounts for 2015
    # ------------------------------------------------------------------
    year_of_interest = 2015
    borrowed_2015 = allowance_amount(year_of_interest, "borrowed")
    other_2015 = allowance_amount(year_of_interest, "other")

    # ------------------------------------------------------------------
    # Step-2: Compute the percentage relationship (borrowed / other)
    # ------------------------------------------------------------------
    raw_pct = compute_percentage(borrowed_2015, other_2015)  # returns float, e.g. 61.538...

    # ------------------------------------------------------------------
    # Step-3: Nicely format the percentage to a single decimal place
    # ------------------------------------------------------------------
    answer = format_as_percentage(raw_pct, decimals=1)  # "61.5%"

    # ------------------------------------------------------------------
    # Step-4: Persist the answer so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)

    # For convenience when running directly
    print(answer)


if __name__ == "__main__":
    main()
