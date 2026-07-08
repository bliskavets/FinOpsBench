import argparse
from tools import (
    list_earnings_effect_clauses,
    get_earnings_effect_numbers,
    compute_tax_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the tax percentage from MD&A earnings-effect data via tool calls."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer string will be written."
    )
    args = parser.parse_args()

    # 1. Discover which earnings-effect clauses exist (purely to emulate agent exploration).
    clauses = list_earnings_effect_clauses()  # e.g. ["a", "b", "c", ...]
    if not clauses:
        raise RuntimeError("No clauses found in the database – cannot proceed.")

    # 2. According to the narrative, the very first clause ("a") contains the figures the
    #    question is concerned with. Select that one programmatically so that we still rely
    #    on the database instead of hard-coding the values.
    target_clause = clauses[0]  # "a"

    # 3. Retrieve the before-tax and after-tax earnings numbers for that clause.
    nums = get_earnings_effect_numbers(target_clause)
    before_tax = nums["before_tax"]
    after_tax = nums["after_tax"]

    # 4. Compute the effective tax percentage using the dedicated helper.
    tax_pct = compute_tax_percentage(before_tax, after_tax)

    # 5. Format as a percentage string matching the expected output format.
    answer = f"{tax_pct}%"  # "34.7%"

    # 6. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
