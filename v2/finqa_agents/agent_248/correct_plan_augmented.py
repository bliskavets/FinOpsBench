import argparse
from tools_augmented import (
    list_jurisdictions,
    get_total_period_label,
    get_period_id,
    get_nol_amount,
    add_numbers,
)


def compute_total_nol() -> int:
    """Compute the grand-total NOL carry-forwards using *augmented* tools.

    Multi-hop reasoning chain:
        1. Discover what label represents the overall (grand total) period.
        2. Translate that human-readable label into the internal *period_id*.
        3. Ask the database which jurisdictions exist.
        4. For every jurisdiction that matters (federal/state/foreign), pull
           the NOL amount for that period.
        5. Add the separate jurisdiction totals together via the math helper.

    The augmented DB contains a decoy "local" jurisdiction which must be
    ignored, so we explicitly filter for the three known relevant ones.
    """

    # Step 1 – locate the overall period label (e.g. "total").
    total_label = get_total_period_label()

    # Step 2 – convert the label to its surrogate numeric key.
    total_period_id = get_period_id(total_label)

    # Step 3 – inspect available jurisdictions.
    jurisdictions = list_jurisdictions()

    # Only these jurisdictions contribute to **net operating loss** figures.
    relevant = {"federal", "state", "foreign"}

    # Step 4 – collect amounts for each relevant jurisdiction.
    amounts = []
    for juris in jurisdictions:
        if juris not in relevant:
            # Skip the decoy / irrelevant ones (e.g. "local").
            continue
        amt = get_nol_amount(total_period_id, juris)
        amounts.append(amt)

    # Sanity-check that we captured all three components.
    if len(amounts) != 3:
        raise RuntimeError(
            "Expected figures for 3 jurisdictions, got %d. Jurisdictions list: %s"
            % (len(amounts), jurisdictions)
        )

    # Step 5 – final aggregation via helper arithmetic tool.
    grand_total = add_numbers(amounts)
    return grand_total


def main():
    parser = argparse.ArgumentParser(
        description="Derive the total NOL carry-forwards via augmented tool set."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written."
    )
    args = parser.parse_args()

    answer = compute_total_nol()

    # Persist the plain numeric answer (no extra formatting).
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()
