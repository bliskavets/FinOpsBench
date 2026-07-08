import argparse
from pathlib import Path

# Import the public tools created in tools.py
from tools import (
    get_avg_daily_var_interest_rates,
    compute_percentage_change,
)


def main(output_path: str) -> None:
    """Compute the required percentage change and write it to *output_path*.

    Steps (explicitly mirroring the reasoning an agent is expected to follow):
      1. Retrieve Average Daily VaR for the interest-rates risk category for 2016.
      2. Retrieve the same metric for 2017.
      3. Calculate the percentage change from 2016 → 2017.
      4. Persist the answer (as a string, e.g., "-11%") to *output_path*.
    """
    # 1 & 2 – fetch the relevant figures via the tool wrappers
    var_2016 = get_avg_daily_var_interest_rates(2016)
    var_2017 = get_avg_daily_var_interest_rates(2017)

    # 3 – compute the percentage change using the dedicated helper
    answer = compute_percentage_change(var_2016, var_2017)

    # 4 – write the result
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percentage change in average daily VaR for interest rates between 2016 and 2017 using provided tools."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()
    main(args.output)
