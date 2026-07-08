import argparse
from pathlib import Path

# Import ONLY the public tools exposed to the agent
from tools_augmented import (
    search_indices,
    get_index_id,
    get_index_cumulative_value_by_id,
    compute_percentage_change,
    format_as_percentage,
)

# ---------------------------------------------------------------------------
# Constants that define the investment window
# ---------------------------------------------------------------------------
TARGET_KEYWORD = "s&p"          # keyword used to locate the S&P 500 row
START_DATE = "2010-10-31"       # date of the initial $100 investment
END_DATE = "2011-10-30"         # liquidation one year later


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to store the final answer")
    args = parser.parse_args()

    # --- Hop 1: discover the exact index name via the search facility
    matching_indices = search_indices(TARGET_KEYWORD)
    if not matching_indices:
        raise RuntimeError(f"No indices found containing keyword '{TARGET_KEYWORD}'.")

    # In this synthetic universe, the first match *should* be the desired one.
    index_name = matching_indices[0]

    # --- Hop 2: translate the textual name into an internal numeric ID
    index_id = get_index_id(index_name)

    # --- Hop 3: fetch cumulative values for the two relevant dates
    start_val = get_index_cumulative_value_by_id(index_id, START_DATE)
    end_val = get_index_cumulative_value_by_id(index_id, END_DATE)

    # --- Hop 4: compute the one-year percentage change
    pct_change = compute_percentage_change(start_val, end_val)

    # --- Hop 5: pretty-print the result as a percentage string with one decimal
    answer = format_as_percentage(pct_change, decimals=1)

    # Persist the answer
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
