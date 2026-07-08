import argparse
from tools import (
    get_available_jurisdictions,
    get_nol_amount_for_period,
    add_numbers,
)

def compute_total_nol() -> int:
    """Compute the grand-total net operating loss (NOL) carry-forwards.

    Strategy (multi-hop, mirrors what an autonomous agent should do):
        1. Ask the database which jurisdictions are present.
        2. For each jurisdiction, request the NOL amount for the *total* period.
        3. Add the numbers together via the provided arithmetic helper.
    """
    jurisdictions = get_available_jurisdictions()

    # Collect every jurisdiction’s *total* amount as a separate hop.
    nol_amounts = []
    for juris in jurisdictions:
        amt = get_nol_amount_for_period(juris, years_range="total")
        nol_amounts.append(amt)

    # One more hop: use the separate math utility to compute the grand total.
    grand_total = add_numbers(nol_amounts)
    return grand_total


def main():
    parser = argparse.ArgumentParser(description="Derive the total NOL carry-forwards using the public tools.")
    parser.add_argument("--output", required=True, help="Path to the file that will contain the answer.")
    args = parser.parse_args()

    answer = compute_total_nol()

    # Write the answer as a plain string (no extra formatting).
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
