import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of total costs that occur after 2022.")
    parser.add_argument("--output", required=True, help="Output file to write the answer to.")
    args = parser.parse_args()

    # ---------------- Scenario specific data (taken from the financial note table) ---------------- #
    # All figures are in thousands of dollars, exactly as they appear in the disclosure
    cost_schedule = {
        2018: 148_716,
        2019: 132_547,
        2020: 119_639,
        2021: 107_400,
        2022: 102_884,
        "thereafter": 857_454,  # costs that occur after 2022
    }

    # Compute total cost directly from the schedule (safer than trusting any printed total)
    total_cost = sum(cost_schedule.values())
    thereafter_cost = cost_schedule["thereafter"]

    # Calculate the percentage of total costs that are scheduled for the period "thereafter" (i.e., after 2022)
    percentage = thereafter_cost / total_cost * 100

    # Round to two decimal places, which is the usual presentation standard in such questions
    answer = f"{percentage:.2f}%"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
