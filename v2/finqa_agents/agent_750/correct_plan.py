import argparse

# Import the tools created in tools.py
from tools import get_benefit_payment


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1: retrieve the individual payment figures (in millions)
    payment_2015 = get_benefit_payment("2015")
    payment_2016_2020 = get_benefit_payment("2016-2020")

    # Step 2: compute the ratio (2016-2020 amount divided by 2015 amount)
    ratio = payment_2016_2020 / payment_2015

    # Step 3: format the answer so it matches the expected representation (strip trailing zeros)
    formatted_ratio = (
        f"{ratio:.2f}".rstrip("0").rstrip(".") if "." in f"{ratio:.2f}" else f"{ratio:.2f}"
    )

    # Step 4: write the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(formatted_ratio)


if __name__ == "__main__":
    main()
