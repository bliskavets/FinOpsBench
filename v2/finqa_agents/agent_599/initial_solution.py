import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # --- Data taken from the table embedded in the scenario description ---
    # Values are in millions
    net_sales = {
        2018: 2014,
        2017: 217,
        2016: 908,
    }

    income_from_operations = {
        2018: 21,
        2017: 30,
        2016: 111,
    }

    # We need the operating income return on sales for the discontinued glass segment in 2017.
    year = 2017
    income = income_from_operations[year]
    sales = net_sales[year]

    # Return on sales = operating income / net sales * 100
    ros = income / sales * 100  # result in percentage

    # Round to one decimal place as in the expected answer (13.8%)
    ros_rounded = round(ros, 1)
    answer = f"{ros_rounded}%"

    # Write the answer to the output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
