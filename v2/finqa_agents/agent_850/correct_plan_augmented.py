import argparse
from tools_augmented import (
    resolve_regulation_alias,
    get_regulation_impacts,
    pick_years,
    sum_millions,
)


def main():
    """Derive the total Dodd-Frank negative revenue impact for 2011-2012.

    The augmented database separates information across multiple tables and
    requires a short reasoning chain:
        1. Map the human-readable alias ("Dodd-Frank") to the internal
           `regulation_id`.
        2. Retrieve *all* negative yearly impact records for that ID.
        3. Filter the list so we keep only the fiscal years 2011 and 2012.
        4. Sum the two magnitudes to produce the final answer (in millions).
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Alias → regulation_id
    # ------------------------------------------------------------------
    dodd_frank_id = resolve_regulation_alias("Dodd-Frank")

    # ------------------------------------------------------------------
    # 2. Pull *negative* impact rows for that regulation
    # ------------------------------------------------------------------
    negative_impacts = get_regulation_impacts(dodd_frank_id, impact_type="negative")

    # ------------------------------------------------------------------
    # 3. Keep only 2011 & 2012 values
    # ------------------------------------------------------------------
    amounts_needed = pick_years(negative_impacts, years=[2011, 2012])

    # ------------------------------------------------------------------
    # 4. Sum and persist as plain text
    # ------------------------------------------------------------------
    total_impact = int(sum_millions(amounts_needed))

    with open(args.output, "w") as fh:
        fh.write(str(total_impact))


if __name__ == "__main__":
    main()
