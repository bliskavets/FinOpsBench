import argparse

# Import the *augmented* tool-set that exposes only low-level primitives.
# We purposefully do **NOT** rely on the single-hop helper
# `get_total_count_for()` so that the solution demonstrates a true multi-hop
# reasoning chain similar to what an agent will have to perform.
from tools_augmented import (
    get_event_ids,
    get_event_total_count,
)


def compute_net_change(year: int, fleet_name: str) -> int:
    """Return deliveries − retirements for the given (year, fleet)."""

    # ------------------------------------------------------------------
    # Hop-1: Identify the *yearly_events* rows for DELIVERIES & RETIREMENTS
    # ------------------------------------------------------------------
    delivery_event_ids   = get_event_ids(year, fleet_name, "delivery")
    retirement_event_ids = get_event_ids(year, fleet_name, "retirement")

    # Sanity check: For the crafted dataset we expect at least one row for
    # each category so that the answer can be derived.
    if not delivery_event_ids:
        raise RuntimeError("No delivery events found – database inconsistent")
    if not retirement_event_ids:
        raise RuntimeError("No retirement events found – database inconsistent")

    # ------------------------------------------------------------------
    # Hop-2: For every *yearly_event* row, inspect its *event_details* rows
    #        and sum their `count` values.  This yields the total number of
    #        aircraft moved per event category.
    # ------------------------------------------------------------------
    deliveries_total = sum(get_event_total_count(eid) for eid in delivery_event_ids)
    retirements_total = sum(get_event_total_count(eid) for eid in retirement_event_ids)

    # ------------------------------------------------------------------
    # Final arithmetic – this is *still* an independent hop because the
    # arithmetic is not hidden inside any helper function.
    # ------------------------------------------------------------------
    return deliveries_total - retirements_total


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the net fleet change for 2016 (augmented DB).")
    parser.add_argument("--output", required=True, help="File path where the answer will be written (as text).")
    args = parser.parse_args()

    net_change = compute_net_change(2016, "mainline")

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(net_change))


if __name__ == "__main__":
    main()