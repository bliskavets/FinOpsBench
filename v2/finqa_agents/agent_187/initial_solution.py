import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Source data extracted from the provided table in the scenario description
    data = {
        "jpmorgan_chase": {
            2017: 203.07,
            2018: 189.57
        },
        "s&p_500_index": {
            2017: 157.17,
            2018: 150.27
        }
    }

    # Helper function to compute the percentage decrease between two consecutive years
    def percentage_decrease(initial_value: float, final_value: float) -> float:
        if initial_value == 0:
            raise ValueError("Initial value cannot be zero when computing percentage decrease.")
        decrease = initial_value - final_value
        return (decrease / initial_value) * 100

    # Calculate percentage decreases for each entity
    jpm_pct_decrease = percentage_decrease(data["jpmorgan_chase"][2017], data["jpmorgan_chase"][2018])
    sp500_pct_decrease = percentage_decrease(data["s&p_500_index"][2017], data["s&p_500_index"][2018])

    # Calculate the absolute variation between the two percentage decreases
    variation = abs(jpm_pct_decrease - sp500_pct_decrease)

    # Round to one decimal place to match the expected format (e.g., 2.3%)
    variation_rounded = round(variation, 1)

    answer = f"{variation_rounded}%"

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
