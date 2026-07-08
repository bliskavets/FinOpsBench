import argparse
from tools import get_benchmark_price, compute_percentage_change

def main():
    parser = argparse.ArgumentParser(description="Compute percentage increase in WTI crude oil price from 2009 to 2011")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: retrieve needed benchmark prices using provided tools
    price_2009 = get_benchmark_price("WTI Crude Oil", 2009)
    price_2011 = get_benchmark_price("WTI Crude Oil", 2011)

    # Step 2: compute percentage increase
    pct_increase = compute_percentage_change(price_2009, price_2011, decimals=1)

    answer = f"{pct_increase}%"  # format as a percentage string

    # Step 3: write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
