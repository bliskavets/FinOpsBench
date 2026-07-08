import argparse
from tools import get_useful_life_years, calculate_straight_line_amortization_rate


def main(output_path: str):
    # Step 1: Pull the weighted-average useful life of the required asset from the DB
    useful_life_years = get_useful_life_years("purchased technology")

    # Step 2: Transform that raw figure into the annual amortization rate
    rate_value = calculate_straight_line_amortization_rate(useful_life_years)

    # Step 3: Format as a percentage string that matches reporting convention
    answer = f"{rate_value:.1f}%"  # e.g. 16.7%

    # Persist the answer so the grader can pick it up
    with open(output_path, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)
