import argparse

from tools_augmented import (
    list_obligation_types,
    get_earliest_future_period_label,
    get_obligation_amount_for_period,
    get_total_obligation_amount,
)


def compute_next_12_months_portion() -> str:
    """Compute the percentage share of the *minimum* sponsorship & marketing
    obligations that will fall due during the next 12-month fiscal period.

    Multi-hop reasoning path:
      1. Discover which obligation types exist (we expect to find the canonical
         "minimum" type among them).
      2. Identify the earliest fiscal period – that corresponds to the upcoming
         12-month window.
      3. Query the obligation amount for that period for the *minimum* type.
      4. Retrieve the grand total of *minimum* obligations across all periods.
      5. Calculate the percentage and format with one decimal place followed by
         a percent sign.
    """
    # Step-1: ensure we know the canonical obligation type name.
    obligation_types = list_obligation_types()
    if "minimum" not in obligation_types:
        raise RuntimeError("Expected obligation type 'minimum' not found in database.")
    min_type = "minimum"

    # Step-2: earliest period label (chronologically first in the DB)
    first_period_label = get_earliest_future_period_label()

    # Step-3: amount due in that earliest period for the minimum type
    next_12m_amount = get_obligation_amount_for_period(first_period_label, min_type)

    # Step-4: total of all future minimum obligations
    total_minimum_obligations = get_total_obligation_amount(min_type)

    # Step-5: compute percentage
    portion_pct = round((next_12m_amount / total_minimum_obligations) * 100, 1)
    return f"{portion_pct}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute portion of total minimum sponsorship payments due in next 12 months using augmented tools.",
    )
    parser.add_argument("--output", required=True, help="File path to write the computed answer.")
    args = parser.parse_args()

    answer = compute_next_12_months_portion()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
