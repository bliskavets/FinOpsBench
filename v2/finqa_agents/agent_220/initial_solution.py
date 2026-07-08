import argparse


def compute_goodwill_percentage():
    """Compute what percentage of the estimated purchase price is goodwill based on the figures
    provided in the accompanying disclosure table.
    The table gives (in thousands):
        - Goodwill: 145,900
        - Estimated purchase price: 220,600
    The requested percentage is goodwill / purchase_price expressed as a whole percent.
    The disclosure answer in the 10-K rounds to the nearest whole number.
    """
    goodwill = 145_900
    estimated_purchase_price = 220_600
    percentage = goodwill / estimated_purchase_price * 100
    # The narrative answer rounds to the nearest whole percentage.
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_goodwill_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()