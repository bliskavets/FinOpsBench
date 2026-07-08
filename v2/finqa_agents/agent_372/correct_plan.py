import argparse
from tools import list_instruments_on_date, get_fair_value_impact


def compute_total_fair_value(date_iso: str) -> float:
    """Compute the total fair-value impact on the specified ISO date."""
    instruments = list_instruments_on_date(date_iso)
    total = 0.0
    for inst in instruments:
        impact = get_fair_value_impact(inst, date_iso)
        if impact is None:
            # Should not happen given the way the DB is populated, but keep code robust
            continue
        total += impact
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute total fair-value impact for May-28-2006 using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    target_date = "2006-05-28"
    total = compute_total_fair_value(target_date)

    # Convert to int if it is an integer value (e.g., 13.0 -> 13)
    answer_str = str(int(total) if total.is_integer() else total)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
