import argparse

from tools_augmented import (
    get_year_id,
    get_debt_category_id,
    get_debt_maturity_amount,
    get_debt_total_amount,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute percent of total non-recourse debt due in 2015 using augmented DB/tools"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ---- Step 1: resolve surrogate keys ----
    year_id = get_year_id("2015")
    category_id = get_debt_category_id("non-recourse")

    # ---- Step 2: fetch atomic values ----
    due_2015_millions = get_debt_maturity_amount(year_id, category_id)
    total_nonrecourse_millions = get_debt_total_amount(category_id)

    # ---- Step 3: compute required percentage (rounded to nearest whole number) ----
    percentage = round(due_2015_millions / total_nonrecourse_millions * 100)
    answer = f"{percentage}%"

    # ---- Step 4: persist answer ----
    with open(args.output, "w") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
