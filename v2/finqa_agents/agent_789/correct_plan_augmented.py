import argparse
from typing import List

from tools_augmented import (
    list_events_by_date,
    get_instrument_for_event,
    get_rate_for_event,
    compute_difference,
    format_percentage,
)


# ---------------------------------------------------------------------------
# Helper utilities (kept *inside* this file – **not** exported as tools)
# ---------------------------------------------------------------------------

def _pick_event(event_ids: List[int], keyword: str) -> int:  # noqa: D401
    """Return the first event whose instrument name contains *keyword*.

    The search is case-insensitive.  Raises ``ValueError`` if no such
    event can be found – this would indicate that the database seeding
    has changed in an incompatible way.
    """
    keyword_lc = keyword.lower()
    for eid in event_ids:
        name = get_instrument_for_event(eid).lower()
        if keyword_lc in name:
            return eid
    raise ValueError(f"No event with instrument containing '{keyword}'.")


# ---------------------------------------------------------------------------
# Main multi-hop plan – mirrors the logic an agent is expected to follow
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # Step 1️⃣  Locate all events that happened in the two reference months/years
    aug_2012_events = list_events_by_date("august", 2012)
    dec_2014_events = list_events_by_date("december", 2014)

    # Step 2️⃣  Out of potentially multiple events on the same date, pick the
    #           *specific* instrument we care about (2022- and 2025-notes).
    aug_event_id = _pick_event(aug_2012_events, "2022")
    dec_event_id = _pick_event(dec_2014_events, "2025")

    # Step 3️⃣  Fetch the *effective* rates for those events
    rate_aug_2012 = get_rate_for_event(aug_event_id, "effective")  # 3.32
    rate_dec_2014 = get_rate_for_event(dec_event_id, "effective")  # 3.11

    # Step 4️⃣  Compute the change (December 2014 minus August 2012)
    delta = compute_difference(rate_aug_2012, rate_dec_2014)

    # Step 5️⃣  Pretty-format the result (e.g. "-0.21%")
    answer = format_percentage(delta)

    with open(args.output, "w") as fp:
        fp.write(answer)

    # Return for potential import-time tests
    return answer


if __name__ == "__main__":
    main()
