import argparse
from pathlib import Path

# Import the augmented tool set
from tools_augmented import (
    get_executive_id,
    get_option_grant_row,
    get_price_by_id,
    multiply,
    convert_to_millions,
)

# ---------------------------------------------------------------------------
# Constants for the task
# ---------------------------------------------------------------------------
TARGET_EXECUTIVE = "leo p . denault"
TARGET_YEAR = 2008


def main():
    parser = argparse.ArgumentParser(
        description="Compute the total dollar value (in millions) of Leo P. Denault's 2008 stock-option grant using the augmented tool chain.")
    parser.add_argument("--output", required=True, help="Path to write the final answer string.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve executive → internal ID
    # ------------------------------------------------------------------
    exec_id = get_executive_id(TARGET_EXECUTIVE)
    if exec_id is None:
        raise ValueError(f"Executive '{TARGET_EXECUTIVE}' not found in database.")

    # ------------------------------------------------------------------
    # 2. Fetch the option-grant record for the target year.  The helper
    #    returns the (option_count, price_id) tuple, selecting the largest
    #    grant if multiple exist (per implementation doc-string).
    # ------------------------------------------------------------------
    grant_info = get_option_grant_row(exec_id, TARGET_YEAR)
    if grant_info is None:
        raise ValueError(f"No option grant found for {TARGET_EXECUTIVE} in {TARGET_YEAR}.")

    option_count, price_id = grant_info

    # ------------------------------------------------------------------
    # 3. Resolve the exercise price via the price_id foreign key
    # ------------------------------------------------------------------
    exercise_price = get_price_by_id(price_id)
    if exercise_price is None:
        raise ValueError(f"Price id {price_id} could not be resolved.")

    # ------------------------------------------------------------------
    # 4. Compute the total dollar value then convert to millions (1-dp)
    # ------------------------------------------------------------------
    total_dollars = multiply(option_count, exercise_price)
    total_millions = convert_to_millions(total_dollars, decimals=1)

    # ------------------------------------------------------------------
    # 5. Persist the answer exactly as a plain string (no units)
    # ------------------------------------------------------------------
    answer_str = str(total_millions)
    with open(Path(args.output), "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
