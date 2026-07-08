import argparse

def compute_operating_income_return_on_sales():
    """Compute operating income return on sales (%) for the discontinued glass segment in 2016
    based on the figures extracted from the scenario's table.
    """
    # Figures manually transcribed from the scenario's table (in millions of USD)
    net_sales = {
        "2018": 2014,
        "2017": 217,
        "2016": 908,
    }

    income_from_operations = {
        "2018": 21,
        "2017": 30,
        "2016": 111,
    }

    # Calculate return on sales for 2016
    ros_2016 = (income_from_operations["2016"] / net_sales["2016"]) * 100
    # Round to one decimal place to match reporting convention
    ros_2016_rounded = round(ros_2016, 1)

    return f"{ros_2016_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute operating income return on sales for the discontinued glass segment in 2016.")
    parser.add_argument("--output", type=str, required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_operating_income_return_on_sales()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
