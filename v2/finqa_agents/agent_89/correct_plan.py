import argparse

from tools import get_yearly_non_recourse_maturity, get_total_non_recourse_debt


def main():
    parser = argparse.ArgumentParser(
        description="Compute what percentage of total non-recourse debt is due in 2015"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Retrieve the amount maturing in the target year (2015)
    due_2015_millions = get_yearly_non_recourse_maturity("2015")

    # 2. Retrieve the total outstanding non-recourse debt
    total_debt_millions = get_total_non_recourse_debt()

    # 3. Compute the percentage (rounded to nearest whole percent)
    percentage_due = round(due_2015_millions / total_debt_millions * 100)

    # 4. Format the answer exactly as required (e.g. "5%")
    answer = f"{percentage_due}%"

    # 5. Persist the answer so that the evaluation harness can read it
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
