import argparse


def compute_interest_expense_increase():
    """Compute the percentage increase in interest expense from 2017 to 2018.

    The values are taken from the table embedded in the scenario description:
        Year    Interest Expense (in $ millions)
        2018    130.5
        2017    120.6
        2016    115.2
    We interpret the question "what was the increase in the interest expenses during 2017 and 2018?"
    as the relative increase from fiscal year 2017 to fiscal year 2018.
    """
    # Interest expense values (in millions of dollars) extracted from the scenario's table
    interest_expense = {
        2018: 130.5,
        2017: 120.6,
        2016: 115.2,
    }

    increase = interest_expense[2018] - interest_expense[2017]
    percent_increase = (increase / interest_expense[2017]) * 100

    # Round to two decimal places as shown in the correct answer
    return f"{percent_increase:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    answer = compute_interest_expense_increase()

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
