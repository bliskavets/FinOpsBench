import argparse

from tools import get_floating_rate_note_amount, compute_ratio

def main():
    parser = argparse.ArgumentParser(description="Derive the requested ratio using pre-built tools.")
    parser.add_argument("--output", required=True, help="Destination file for the final answer")
    args = parser.parse_args()

    # --- Step 1: fetch the underlying data (two separate tool invocations) ---
    amount_2016 = get_floating_rate_note_amount(2016)  # $ millions
    amount_2017 = get_floating_rate_note_amount(2017)  # $ millions

    # --- Step 2: compute the ratio (third tool invocation) ---
    ratio = compute_ratio(amount_2016, amount_2017)  # float rounded to 2 decimals

    # Format as a string with exactly two decimal places, matching expected answer format
    answer_str = f"{ratio:.2f}"

    with open(args.output, "w") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
