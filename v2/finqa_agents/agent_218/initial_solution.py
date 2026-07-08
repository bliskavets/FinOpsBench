import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # Data extracted from the disclosure table that accompanies the scenario
    # The code purposefully relies on these figures instead of hard-coding the final
    # answer so the calculation can be verified and re-used.
    wti_prices = {
        2010: 79.61,
        2011: 95.11,
        2012: 94.15,
    }

    start_year = 2010
    end_year = 2012

    start_price = wti_prices[start_year]
    end_price = wti_prices[end_year]

    percentage_increase = (end_price - start_price) / start_price * 100

    # Round to one decimal place, as is typical in financial reports
    answer = f"{percentage_increase:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()