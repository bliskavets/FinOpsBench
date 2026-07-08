import argparse
from pathlib import Path

# Augmented toolset imports
from tools_augmented import (
    get_all_global_var_for_category,
    compute_percentage_change,
)

def main(output_path: str) -> None:
    """Derive the required percentage change using the *augmented* toolset.

    Logical steps (multi-hop):
      1. Fetch the *entire* year-to-value mapping for the "interest rates" risk category
         via `get_all_global_var_for_category` (this returns a dict with 2015-2017 values).
      2. Isolate the 2016 and 2017 Average Daily VaR figures from the returned mapping.
      3. Compute the percentage change 2016 → 2017 using `compute_percentage_change`.
      4. Persist the resulting string (e.g., "-11%") to the designated output file.
    """

    # Step 1 – retrieve all yearly data for the category in a single call
    yearly_var_map = get_all_global_var_for_category("interest rates")

    # Step 2 – extract the specific years we care about
    var_2016 = yearly_var_map[2016]
    var_2017 = yearly_var_map[2017]

    # Step 3 – compute the percentage change (rounded to nearest int and with % sign)
    answer = compute_percentage_change(var_2016, var_2017)

    # Step 4 – write the answer
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in Average Daily VaR for the interest-rates risk category between 2016 and 2017 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer to.")
    args = parser.parse_args()
    main(args.output)
