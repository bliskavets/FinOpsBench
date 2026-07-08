import argparse
from tools import get_fifo_inventory, get_lifo_inventory

"""
Step-by-step deterministic solution (no LLM):
1. Identify the fiscal year referenced in the question (2005).
2. Use the tool `get_fifo_inventory` to obtain the FIFO valued balance.
3. Use the tool `get_lifo_inventory` to obtain the LIFO valued balance.
4. Compute the percentage change caused by reporting under LIFO instead of FIFO.
     percentage = (lifo − fifo) / fifo × 100
5. Round to one decimal place because the narrative expresses the change as “5.6%”.
6. Write the formatted string (e.g. "5.6%") to the file supplied by the
   `--output` CLI argument so that an external grader can compare it.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    year_of_interest = 2005  # extracted from the natural-language question

    fifo_balance = get_fifo_inventory(year_of_interest)
    lifo_balance = get_lifo_inventory(year_of_interest)

    # Compute percentage increase
    increase = lifo_balance - fifo_balance
    pct_increase = (increase / fifo_balance) * 100.0

    answer = f"{pct_increase:.1f}%"  # one-decimal formatting

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
