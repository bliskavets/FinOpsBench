import argparse

from tools import list_note_issuances, sum_amounts


def main():
    """Compute the total value (in thousands of US$) of all notes issued by
    Kilimanjaro in 2014 and 2015 using the provided tool abstractions.
    The logic purposefully calls two separate tools so that a multi-hop
    reasoning chain is required:
      1. Retrieve the individual issuance amounts with `list_note_issuances`.
      2. Aggregate them via `sum_amounts`.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: fetch all issuances for the target issuer and years.
    # ------------------------------------------------------------------
    amounts_thousand = list_note_issuances(
        issuer="Kilimanjaro Re Ltd.", start_year=2014, end_year=2015
    )

    # ------------------------------------------------------------------
    # Step 2: aggregate the amounts.
    # ------------------------------------------------------------------
    total_thousand = sum_amounts(amounts_thousand)

    # ------------------------------------------------------------------
    # Step 3: produce the answer exactly as an integer with no formatting.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(total_thousand))


if __name__ == "__main__":
    main()