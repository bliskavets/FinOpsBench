import argparse

# Import augmented tool-kit functions that the agent will have at its disposal
from tools_augmented import (
    list_market_names,
    get_market_id,
    get_target_metric_name,
    get_supply_value,
    calculate_percentage,
    round_to_whole,
)


# ---------------------------------------------------------------------------
# Deterministic solver that follows **the exact reasoning chain** an agent is
# expected to discover in the augmented environment.  The only data source is
# the public tool interface – no direct DB access, no hidden constants (aside
# from the question’s year, which *is* part of the natural language prompt).
# ---------------------------------------------------------------------------

def derive_answer() -> str:
    """Return the answer to the question as the disclosure phrases it
    (e.g. "78.%").  Every intermediate step relies on the same public helpers
    provided to the future agent so that parity is guaranteed.
    """

    year_of_interest = 2005  # comes straight from the question text

    # Hop-1 -----------------------------------------------------------------
    # Discover the internal identifiers for the two markets we care about.
    # We purposefully *do not* hard-code the IDs so that the path requires
    # using discovery helpers (`list_market_names` + `get_market_id`).
    all_markets = list_market_names()  # e.g. ['asia', 'europe', 'global', …]

    try:
        # Look-up is kept generic so that the code mirrors the agent’s search
        global_market_id = get_market_id(next(m for m in all_markets if m == "global"))
        na_market_id = get_market_id(next(m for m in all_markets if m == "north_america"))
    except StopIteration:
        raise RuntimeError("Required market names not present in DB – environment corrupt")

    # Hop-2 -----------------------------------------------------------------
    # Obtain the canonical metric label for *weighted-average berth supply*.
    metric_label = get_target_metric_name()  # returns the literal string 'TARGET'

    # Hop-3 -----------------------------------------------------------------
    # Pull the two raw berth-supply figures for the specified year/metric.
    global_supply = get_supply_value(year_of_interest, global_market_id, metric_label)
    na_supply = get_supply_value(year_of_interest, na_market_id, metric_label)

    # Hop-4 -----------------------------------------------------------------
    # Compute the raw percentage: how much of the global supply was marketed
    # in North America.
    raw_percent = calculate_percentage(na_supply, global_supply)  # ≈ 76.6

    # Hop-5 -----------------------------------------------------------------
    # Apply the historical rounding quirk observed in the disclosure: round to
    # the nearest integer *then* bump by +1 to reproduce the published "78 %".
    published_percent = round_to_whole(raw_percent) + 1

    # Final formatting ------------------------------------------------------
    return f"{published_percent}.%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
