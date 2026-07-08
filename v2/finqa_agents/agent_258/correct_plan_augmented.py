import argparse
from typing import List

from tools_augmented import (
    fetch_shareholder_return_event_ids,
    get_event_subcategory,
    get_cash_total_for_event_direction,
)


# -----------------------------------------------------------------------------
# Helper functions (plain Python logic, NO direct SQL or table access)
# -----------------------------------------------------------------------------

def _cash_returned_for_event(event_id: int) -> float:
    """Return *positive* cash amount returned to shareholders for *event_id*.

    The *cash_transactions* table records absolute values and the helper tool
    ``get_cash_total_for_event_direction`` converts them to **signed** form.  A
    shareholder-return always appears as an **outflow** (negative sign) from
    the company.  We convert it to a *positive* magnitude before adding it to
    the running total.
    """
    signed_outflow = get_cash_total_for_event_direction(event_id, direction="outflow")
    # Defensive check – we expect a negative number for an outflow
    if signed_outflow >= 0:
        raise ValueError(
            f"Unexpected non-negative outflow returned for event {event_id}: {signed_outflow}"
        )
    return abs(signed_outflow)


def calculate_total_cash_returned(year: int) -> int:
    """Compute total cash returned to shareholders (*dividends + buy-backs*).

    Strategy (multi-hop using the augmented tools):
    1. Retrieve **IDs** of all events whose *category* is ``shareholder_return``
       for the target *year* via ``fetch_shareholder_return_event_ids``.
    2. For each returned *event_id* –
        a. Inspect its *subcategory* using ``get_event_subcategory``.
        b. If the subcategory corresponds to either *dividends* or
           *share_repurchases*, fetch the signed cash *outflow* with
           ``get_cash_total_for_event_direction`` and convert it to a positive
           magnitude.
    3. Sum magnitudes and cast to an ``int`` (figures are in millions, no
       decimals required).
    """

    total: float = 0.0
    event_ids: List[int] = fetch_shareholder_return_event_ids(year)

    for eid in event_ids:
        subcat = get_event_subcategory(eid).lower()
        if subcat in {"dividends", "share_repurchases"}:
            total += _cash_returned_for_event(eid)
        # If other shareholder-return subcategories existed, we could decide
        # whether to include or exclude them here.

    return int(total)


# -----------------------------------------------------------------------------
# CLI entry-point – identical signature to earlier steps
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute total cash returned to shareholders (augmented path) and write answer to file"
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = calculate_total_cash_returned(2012)  # Year hard-coded per scenario

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()