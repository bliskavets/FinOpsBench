import argparse

from tools_augmented import (
    list_all_instruments,
    get_instrument_id,
    list_hedge_records_for_instrument,
    filter_records_by_date,
    filter_records_by_designation,
    extract_notional_amount,
    compute_absolute_difference,
)

# ---------------------------------------------------------------------------
# Constants that reflect the narrative (they are **not** visible to the agent)
# ---------------------------------------------------------------------------
AS_OF_DATE = "2009-10-31"
# The two instruments explicitly described in the scenario paragraph as
# "derivative instruments designated as hedging instruments".
TARGET_INSTRUMENT_NAMES = [
    "Interest rate swap agreements",  # 375 million
    "Analog Devices Inc. notes",      # 128 million
]
# Only these designation types count as being "designated as hedging" in the
# wording of the question.
ALLOWED_DESIGNATIONS = ["fair_value", "cash_flow"]


# ---------------------------------------------------------------------------
# Helper functions (built exclusively from the public tool-API)
# ---------------------------------------------------------------------------

def notional_for_instrument(instrument_name: str) -> float:
    """Return the notional amount (in millions) for *instrument_name* on
    AS_OF_DATE, restricted to ALLOWED_DESIGNATIONS.  The function chains
    multiple tools, mirroring the hops that an agent would have to perform.
    """
    # Hop 1: translate name -> primary-key id
    instr_id = get_instrument_id(instrument_name)

    # Hop 2: fetch *all* hedge records for this instrument (multiple dates / types)
    records = list_hedge_records_for_instrument(instr_id)

    # Hop 3: keep only records for the specific balance-sheet date
    records = filter_records_by_date(records, AS_OF_DATE)

    # Hop 4: keep only those records that correspond to allowed designation types
    records = filter_records_by_designation(records, ALLOWED_DESIGNATIONS)

    if not records:
        raise RuntimeError(
            f"No qualifying hedge record found for '{instrument_name}' on {AS_OF_DATE}."
        )

    # There should be exactly one qualifying record per instrument/date.
    notional = extract_notional_amount(records[0])
    return notional


# ---------------------------------------------------------------------------
# Main (entry-point required by the evaluation harness)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the net difference between the notional amounts of the two designated hedging instruments (augmented DB version)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Obtain notional amounts for the two target instruments via the helper.
    notionals = [notional_for_instrument(name) for name in TARGET_INSTRUMENT_NAMES]

    # Compute |375 – 128| = 247 (in millions)
    answer = compute_absolute_difference(notionals[0], notionals[1])

    # Persist answer
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
