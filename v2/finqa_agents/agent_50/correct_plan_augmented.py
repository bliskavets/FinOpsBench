import argparse

from tools_augmented import (
    list_events,
    get_stage_shares,
    calculate_difference,
)

# --------------------------------------------------------------------------- #
# Constants                                                                    #
# --------------------------------------------------------------------------- #

# We are interested in Visa's 2008 true-up event and the Class USA shares.
EVENT_KEYWORDS = ["true", "up", "2008"]  # a fuzzy signal we will use to pick the event
TARGET_CLASS = "class usa"


# --------------------------------------------------------------------------- #
# Helper logic                                                                 #
# --------------------------------------------------------------------------- #

def _select_event_name() -> str:
    """Pick the event name that corresponds to Visa's 2008 true-up.

    Instead of hard-coding the full string we inspect the event catalogue via
    `list_events()` (one tool invocation) and pick the entry that **contains** all
    of the keywords in `EVENT_KEYWORDS` (case-insensitive).  This extra hop is
    intentional: it forces an agent to reason over the list instead of using a
    fixed literal.
    """
    for name in list_events():
        lname = name.lower()
        if all(k in lname for k in EVENT_KEYWORDS):
            return name
    raise RuntimeError("Could not locate the 2008 true-up event in DB")


# --------------------------------------------------------------------------- #
# Main plan                                                                    #
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(
        description="Compute the delta between pre- and post-true-up Class USA shares using the augmented toolset"
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # 1. Discover the proper event name (first hop).
    event_name = _select_event_name()

    # 2. Fetch the share count right *before* the event (second hop).
    pre_shares = get_stage_shares(TARGET_CLASS, event_name, stage="pre")

    # 3. Fetch the share count right *after* the event (third hop).
    post_shares = get_stage_shares(TARGET_CLASS, event_name, stage="post")

    # 4. Compute the difference via a dedicated arithmetic helper (fourth hop).
    diff = calculate_difference(pre_shares, post_shares)

    # 5. Persist result.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(diff))


if __name__ == "__main__":
    main()
