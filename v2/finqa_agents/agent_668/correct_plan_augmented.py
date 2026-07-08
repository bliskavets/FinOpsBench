import argparse
from tools_augmented import list_settlement_events, get_principal_amount


def compute_gross_adjustment_2009() -> int:
    """Compute the gross adjustment for 2009 from federal + state settlements
    based on *principal* components only.

    The calculation deliberately follows a multi-hop path:
        1. Discover all settlement events from 2009.
        2. Keep only those whose jurisdiction is either "federal" or "state".
        3. For every remaining event fetch its principal amount.
        4. Sum the amounts and round to an integer (millions).
    """
    year = 2009
    events = list_settlement_events(year)  # [(id, jurisdiction, description), ...]

    relevant_ids = [ev_id for ev_id, juris, _ in events if juris.lower() in {"federal", "state"}]

    total = 0.0
    for ev_id in relevant_ids:
        principal_amt = get_principal_amount(ev_id)
        total += principal_amt

    return round(total)


def main():
    parser = argparse.ArgumentParser(description="Correct plan (augmented DB): compute 2009 gross adjustment to unrecognized tax benefits.")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer_int = compute_gross_adjustment_2009()
    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
