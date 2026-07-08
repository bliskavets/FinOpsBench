import argparse
from tools_augmented import (
    search_accounts,
    get_open_and_close_balances,
    compute_percentage_growth,
    format_percentage,
)


def choose_level3_account(candidates):
    """Return the most plausible Level-3 account name from search results."""
    # Prefer an exact (case-insensitive) match first
    for name in candidates:
        if name.lower() == "level 3 fair value measurement":
            return name
    # Otherwise, pick the first candidate containing the keyword pattern
    for name in candidates:
        if "level 3" in name.lower():
            return name
    raise ValueError("Level 3 account not found in candidates list")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step 1 – identify the relevant account via a keyword search
    keyword = "level 3"
    matching_accounts = search_accounts(keyword)
    level3_account = choose_level3_account(matching_accounts)

    # Step 2 – obtain opening & closing balances for 2015
    opening_2015, closing_2015 = get_open_and_close_balances(level3_account, 2015)

    # Step 3 – compute growth percentage
    growth_raw = compute_percentage_growth(opening_2015, closing_2015)

    # Step 4 – format to one decimal place
    answer = format_percentage(growth_raw, decimals=1)

    # Output the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
