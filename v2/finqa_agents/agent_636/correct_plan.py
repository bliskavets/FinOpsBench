import argparse
from tools import (
    list_obligation_names,
    get_obligation_id_by_name,
    get_obligation_total_by_id,
    get_overall_total_contractual_obligations,
)


def _find_long_term_debt_obligation_id() -> int:
    """Locate the obligation id for the *long-term debt obligations* row.

    We purposefully perform the search in two hops:
      1. Inspect the list of all obligation names that the database knows about.
      2. Use a *partial* name query to retrieve the internal id.

    This mimics the kind of reasoning an agent would need to do when only a
    fragment of the name is known ahead of time.
    """
    names = list_obligation_names()

    # First confirm that a name containing the key phrase exists.
    target_fragment = "long-term debt".lower()
    candidate_name = next((n for n in names if target_fragment in n.lower()), None)
    if candidate_name is None:
        raise ValueError("Could not locate the obligation row for long-term debt.")

    # Now obtain the row id using the helper tool (this is a second hop).
    obligation_id = get_obligation_id_by_name(target_fragment)
    if obligation_id is None:
        raise ValueError("Database did not return an id for the long-term debt obligation.")
    return obligation_id


def compute_long_term_debt_share() -> str:
    """Compute the share (percentage) that long-term debt obligations represent
    within the total contractual obligations and return it formatted as a string
    with a percent sign (e.g., "64%").
    """
    obligation_id = _find_long_term_debt_obligation_id()

    long_term_total = get_obligation_total_by_id(obligation_id)
    if long_term_total is None:
        raise ValueError("Missing total amount for long-term debt obligation.")

    overall_total = get_overall_total_contractual_obligations()
    if overall_total == 0:
        raise ZeroDivisionError("Overall total contractual obligations is zero, cannot compute percentage.")

    percentage = round(long_term_total / overall_total * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_long_term_debt_share()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()