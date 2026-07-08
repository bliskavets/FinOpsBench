import argparse
from pathlib import Path

# Import only the abstractions provided to the agent
from tools_augmented import (
    get_impairment_event_dates,
    get_impairment_charge,
    get_remaining_goodwill,
    compute_pre_impairment_goodwill,
)


def select_relevant_event(unit_name: str) -> str:
    """Return the event-date (ISO-8601) of the FIRST impairment event that
    recorded a *positive* goodwill write-down for the given reporting unit.

    In the provided augmented schema there can be multiple events, including
    assessments with **zero** charge.  The question explicitly refers to the
    impairment that resulted in a $595 m charge and $629 m remaining goodwill
    on 2016-10-01, which is also the **earliest** positive-charge event for the
    unit in the dataset.  We therefore:
        1. List all events with `only_positive=True` (filters out 0-charge rows).
        2. Pick the chronological *earliest* date from that list.
    """
    positive_events = get_impairment_event_dates(unit_name, only_positive=True)
    if not positive_events:
        raise ValueError(f"No positive-charge impairment events for {unit_name}.")
    # Dates are already returned in ascending order by the SQL (ORDER BY).
    return positive_events[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP-1  Identify the correct impairment event date via discovery tool
    # ------------------------------------------------------------------
    reporting_unit = "Surface Mining & Technology"
    event_date = select_relevant_event(reporting_unit)

    # ------------------------------------------------------------------
    # STEP-2  Retrieve atomic financial figures for that event
    # ------------------------------------------------------------------
    impairment_charge = get_impairment_charge(reporting_unit, event_date)
    remaining_goodwill = get_remaining_goodwill(reporting_unit, event_date)

    # ------------------------------------------------------------------
    # STEP-3  Derive the *pre-impairment* goodwill balance requested
    # ------------------------------------------------------------------
    pre_impairment_goodwill = compute_pre_impairment_goodwill(
        impairment_charge, remaining_goodwill
    )

    # ------------------------------------------------------------------
    # Persist the result so that the evaluation harness can inspect it
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(pre_impairment_goodwill))


if __name__ == "__main__":
    main()
