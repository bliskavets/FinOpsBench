import argparse
from tools_augmented import (
    find_entity_id,
    get_year_id,
    get_cumulative_return,
    compute_percentage_ratio,
)

# Constants that define the target entities and year for the query
STATE_STREET_NAME = "state street corporation"
SP500_NAME = "s&p 500 index"
TARGET_YEAR = 2012


def main(output_path: str):
    """Compute the required percentage using the augmented tool chain and
    write the final answer to *output_path*.
    """

    # ------------------------------------------------------------------
    # 1) Resolve human-readable names to internal database identifiers.
    # ------------------------------------------------------------------
    state_street_id = find_entity_id(STATE_STREET_NAME)
    sp500_id = find_entity_id(SP500_NAME)

    # ------------------------------------------------------------------
    # 2) Convert the calendar year to the corresponding internal year_id.
    # ------------------------------------------------------------------
    year_id = get_year_id(TARGET_YEAR)

    # ------------------------------------------------------------------
    # 3) Retrieve the cumulative return figures using (entity_id, year_id).
    # ------------------------------------------------------------------
    state_street_return = get_cumulative_return(state_street_id, year_id)
    sp500_return = get_cumulative_return(sp500_id, year_id)

    # ------------------------------------------------------------------
    # 4) Compute the required percentage ratio and persist the answer.
    # ------------------------------------------------------------------
    answer = compute_percentage_ratio(state_street_return, sp500_return)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan using augmented tools")
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()

    main(args.output)
