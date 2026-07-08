import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # From the provided table in the scenario description
    num_employees_1999 = 17213
    num_employees_2000 = 17604

    # Compute growth rate
    growth_rate = (num_employees_2000 - num_employees_1999) / num_employees_1999 * 100

    # Round to one decimal place as presented in the report (2.3%)
    answer = f"{growth_rate:.1f}%"

    # write result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
