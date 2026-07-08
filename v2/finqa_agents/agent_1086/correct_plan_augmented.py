import argparse

from tools_augmented import (
    fetch_issuer_id,
    fetch_instrument_id,
    list_issuance_amounts,
    aggregate_amounts,
)


def main():
    """Compute the total value (in thousands of US$) of all *note* issuances
    by Kilimanjaro in 2014–2015 using the *augmented* tool-layer.
    
    Multi-hop chain of calls:
      1. Resolve issuer name –> internal issuer_id.
      2. Resolve instrument type "notes" –> instrument_id.
      3. Retrieve individual issuance amounts that satisfy all filters.
      4. Aggregate them via a dedicated helper.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Look up the primary keys needed for querying the fact table
    # ------------------------------------------------------------------
    issuer_id = fetch_issuer_id("Kilimanjaro Re Ltd.")
    if issuer_id is None:
        raise RuntimeError("Issuer 'Kilimanjaro Re Ltd.' not found in DB")

    instrument_id = fetch_instrument_id("notes")
    if instrument_id is None:
        raise RuntimeError("Instrument type 'notes' not found in DB")

    # ------------------------------------------------------------------
    # 2) Pull the raw issuance amounts for the target time window
    # ------------------------------------------------------------------
    issuance_amounts = list_issuance_amounts(
        issuer_id=issuer_id,
        instrument_id=instrument_id,
        start_year=2014,
        end_year=2015,
    )

    # ------------------------------------------------------------------
    # 3) Aggregate to obtain the final answer (still in *thousands*)
    # ------------------------------------------------------------------
    total_thousand = aggregate_amounts(issuance_amounts)

    # ------------------------------------------------------------------
    # 4) Persist the answer as a plain integer, no extra formatting
    # ------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(str(total_thousand))


if __name__ == "__main__":
    main()
