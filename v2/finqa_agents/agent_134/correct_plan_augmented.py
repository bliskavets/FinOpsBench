import argparse

from tools_augmented import (
    lookup_issuer_id,
    list_security_issuance_ids,
    filter_issuance_ids_by_period,
    list_note_ids_from_issuances,
    sum_face_values_thousand,
)


# ---------------------------------------------------------------------------
# Deterministic reference solution (augmented environment)
# ---------------------------------------------------------------------------
# The objective is identical to the non-augmented environment: compute the
# total face value (expressed in thousands of USD) of all notes issued by
# Kilimanjaro between 2014-01-01 and 2017-12-31, inclusive.
#
# With the richer schema we must traverse several tables:
#   issuers  →  security_issuances  →  notes
#
# The plan implemented below mirrors the intended multi-hop reasoning path an
# agent is expected to discover when only the tools are available.
# ---------------------------------------------------------------------------


def compute_kili_total_notes_thousand() -> int:
    """Return the aggregated face value (×1,000 USD) of Kilimanjaro notes
    issued between 2014-01-01 and 2017-12-31 using only the public tools from
    tools_augmented.py.
    """

    # 1. Translate issuer name → internal id
    kili_id = lookup_issuer_id("Kilimanjaro")

    # 2. Enumerate *all* security issuance ids for that issuer
    all_issuance_ids = list_security_issuance_ids(kili_id)

    # 3. Keep only those within the relevant date window
    window_issuance_ids = filter_issuance_ids_by_period(
        all_issuance_ids, "2014-01-01", "2017-12-31"
    )

    # 4. For those issuances, retrieve the associated note ids
    note_ids = list_note_ids_from_issuances(window_issuance_ids)

    # 5. Aggregate their face_value_thousand (no FX conversion: all relevant
    #    rows are denominated in USD; distractor EUR/GBP notes are outside
    #    the date range and therefore excluded).
    total_thousand = sum_face_values_thousand(note_ids)

    return total_thousand


def main():
    parser = argparse.ArgumentParser(
        description="Compute total value (in thousands) of Kilimanjaro notes issued 2014-2017 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    result = compute_kili_total_notes_thousand()

    # Persist the answer as a plain string for the evaluator
    with open(args.output, "w") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
