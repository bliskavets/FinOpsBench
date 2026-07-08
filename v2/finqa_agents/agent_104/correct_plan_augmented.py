import argparse
from tools_augmented import (
    find_index_id_by_name,
    get_index_value_by_id,
    calculate_return_percentage,
    calculate_profit_from_investment,
    round_to_nearest_ten_thousand,
)

# ---------------------------------------------------------------------------
# Constants describing the investment scenario to be solved
# ---------------------------------------------------------------------------
INDEX_NAME = "NASDAQ Composite"  # which market index we invest in
START_DATE = "2009-01-03"        # day the cash goes in
END_DATE = "2010-01-02"          # day the position is closed
PRINCIPAL = 1_000_000            # dollars initially invested


def main() -> None:  # pragma: no cover
    """Follow the multi-hop strategy, calling the high-level tools only."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 – Resolve the internal identifier of the requested index.
    # ---------------------------------------------------------------------
    index_id = find_index_id_by_name(INDEX_NAME)

    # ---------------------------------------------------------------------
    # Step 2 – Retrieve the (indexed) level on both relevant dates.
    # ---------------------------------------------------------------------
    initial_level = get_index_value_by_id(index_id, START_DATE)
    final_level = get_index_value_by_id(index_id, END_DATE)

    # ---------------------------------------------------------------------
    # Step 3 – Translate the change in index level into a return percentage.
    # ---------------------------------------------------------------------
    return_pct = calculate_return_percentage(initial_level, final_level)

    # ---------------------------------------------------------------------
    # Step 4 – Convert that percentage into a dollar profit on the principal.
    # ---------------------------------------------------------------------
    raw_profit = calculate_profit_from_investment(PRINCIPAL, return_pct)

    # ---------------------------------------------------------------------
    # Step 5 – Apply the rounding convention used in the disclosure document.
    # ---------------------------------------------------------------------
    reported_profit = round_to_nearest_ten_thousand(raw_profit)

    # ---------------------------------------------------------------------
    # Persist answer so the evaluation harness can pick it up.
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(reported_profit))


if __name__ == "__main__":  # pragma: no cover
    main()
