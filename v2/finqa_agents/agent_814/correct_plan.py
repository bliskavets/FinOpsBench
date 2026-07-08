import argparse
from tools import get_unrecognized_tax_balance, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Correct plan to compute the percentage change in the balance of gross liability for unrecognized tax benefits from 2016 to 2017")
    parser.add_argument("--output", required=True, help="Path where the final answer should be written")
    args = parser.parse_args()

    # 1. Fetch the balance at end of year for both 2017 and 2016 (two separate tool calls)
    balance_2017 = get_unrecognized_tax_balance(2017)
    balance_2016 = get_unrecognized_tax_balance(2016)

    # 2. Calculate the percentage change using the helper tool
    pct_change = calculate_percentage_change(balance_2017, balance_2016, round_to=1)

    # 3. Format the answer with the sign and one decimal place
    #    Positive percentages should show a plus sign, negatives already include '-'
    if pct_change > 0:
        answer = f"+{pct_change:.1f}%"
    else:
        answer = f"{pct_change:.1f}%"

    # 4. Write the answer to the specified output file
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
