import argparse
from tools import get_goodwill_balance, calc_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in goodwill balance from 2015 to 2016 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step 1: Retrieve the goodwill balance for the two fiscal years via the abstraction tools
    bal_2015 = get_goodwill_balance(2015)
    bal_2016 = get_goodwill_balance(2016)

    # Step 2: Compute the percentage change leveraging the calculation utility tool
    pct_change = calc_percentage_change(bal_2015, bal_2016)

    # Step 3: Format the answer to one decimal place followed by a percentage sign
    answer = f"{pct_change:.1f}%"

    # Step 4: Persist the result so the evaluation script can read it later
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
