import argparse
from tools_augmented import (
    get_benchmark_id_by_name,
    get_price_cents,
    convert_cents_to_dollars,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File where the final answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Lookup internal identifier for the WTI benchmark                
    # ------------------------------------------------------------------
    benchmark_name = "wti crude oil"
    benchmark_id = get_benchmark_id_by_name(benchmark_name)

    # ------------------------------------------------------------------
    # 2. Retrieve raw yearly prices *in cents* for the two comparison
    #    years and convert them to U.S. dollars.                         
    # ------------------------------------------------------------------
    start_year, end_year = 2010, 2012

    start_price_cents = get_price_cents(benchmark_id, start_year)
    end_price_cents = get_price_cents(benchmark_id, end_year)

    start_price_dollars = convert_cents_to_dollars(start_price_cents)
    end_price_dollars = convert_cents_to_dollars(end_price_cents)

    # ------------------------------------------------------------------
    # 3. Compute the percentage change between 2010 and 2012             
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(start_price_dollars, end_price_dollars)

    # ------------------------------------------------------------------
    # 4. Format to one decimal place followed by a percent sign and save 
    # ------------------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()