import argparse
from tools import get_risk_free_rate, compute_percent_increase

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the final answer')
    args = parser.parse_args()

    # --- Step 1: gather the two risk-free interest rates using the dedicated DB tools ---
    rate_2004 = get_risk_free_rate(2004)  # first hop into the DB abstraction
    rate_2006 = get_risk_free_rate(2006)  # second hop into the DB abstraction

    # --- Step 2: compute the percentage increase leveraging the provided math helper ---
    percent_increase = compute_percent_increase(rate_2004, rate_2006)

    # --- Step 3: format the answer exactly as required (two decimal places followed by "%") ---
    answer = f"{percent_increase:.2f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()