import argparse
from tools import (
    get_fifo_inventory,
    get_lifo_inventory,
    compute_percentage_change,
)

def generate_answer() -> str:
    """Utilise the exposed tools to calculate the requested percentage increase.

    Steps
    -----
    1. Fetch 2013 FIFO-net inventory balance.
    2. Fetch 2013 LIFO-net inventory balance.
    3. Compute the percentage change from FIFO to LIFO using the helper tool.
    4. Format to one decimal place followed by a percent sign, matching the
       presentation in the reference answer.
    """
    year = 2013
    fifo_val = get_fifo_inventory(year)
    lifo_val = get_lifo_inventory(year)

    pct_increase = compute_percentage_change(fifo_val, lifo_val)
    # Round to single decimal place as per disclosure conventions
    return f"{pct_increase:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage increase in inventory balance due to LIFO adoption for 2013.")
    parser.add_argument("--output", required=True, help="File in which to write the final answer")
    args = parser.parse_args()

    answer = generate_answer()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
