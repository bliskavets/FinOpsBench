import argparse
from tools_augmented import (
    fetch_quarterly_amounts,
    sum_amounts,
    convert_millions_to_billions,
    fetch_growth_rate,
    compute_previous_year_amount,
)


def main(output_path: str):
    """Compute 2000 operating-expenses (in billions) using the augmented tool-set.

    Logical steps
    -------------
    1. Retrieve 2001 quarterly operating-expenses (millions of USD).
    2. Sum the four quarters → annual figure (millions).
    3. Convert that annual amount to *billions*.
    4. Retrieve the growth-rate (%) from 2000 → 2001.
    5. Compute the 2000 amount via the arithmetic helper.
    6. Persist the answer with two-decimal precision.
    """

    # 1. Quarterly amounts for 2001 (millions)
    q_amounts_2001 = fetch_quarterly_amounts("operating_expenses", 2001)

    # 2. Sum to get the annual total (millions)
    total_2001_millions = sum_amounts(list(q_amounts_2001.values()))

    # 3. Convert to billions
    total_2001_billions = convert_millions_to_billions(total_2001_millions)

    # 4. Growth % from 2000 → 2001
    growth_pct = fetch_growth_rate("operating_expenses", 2000, 2001)

    # 5. Compute 2000 amount (billions)
    amount_2000_billions = compute_previous_year_amount(total_2001_billions, growth_pct)

    # 6. Write answer
    answer = f"{amount_2000_billions:.2f}"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive 2000 operating-expenses using the augmented DB tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file for the final answer."
    )
    args = parser.parse_args()
    main(args.output)
