import argparse

from tools import get_employee_count, calculate_percentage_growth

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1) Fetch the head-count for the two consecutive years
    employees_1999 = get_employee_count(1999)
    employees_2000 = get_employee_count(2000)

    # 2) Compute growth rate using the helper tool
    growth_rate = calculate_percentage_growth(employees_1999, employees_2000)

    # 3) Format as presented in the report (one decimal place + % sign)
    answer = f"{growth_rate:.1f}%"

    # 4) Persist answer so the evaluation script can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
