import argparse
from tools_augmented import (
    get_containerboard_mills_count,
    get_corrugated_plants_count,
    get_corrugated_sheet_plants_count,
    add_numbers,
)


def main():
    parser = argparse.ArgumentParser(
        description="Correct augmented plan – compute total number of containerboard mills and corrugated manufacturing operations"
    )
    parser.add_argument(
        "--output", required=True, help="Path to output file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Fetch the individual atomic counts via dedicated tools
    # ------------------------------------------------------------------
    containerboard_mills = get_containerboard_mills_count()          # 4
    corrugated_plants = get_corrugated_plants_count()                # 37
    corrugated_sheet_plants = get_corrugated_sheet_plants_count()    # 7

    # ------------------------------------------------------------------
    # Step-2  First aggregate the two corrugated sub-types to obtain the
    #         total corrugated manufacturing operations, then add the
    #         containerboard mills count.
    # ------------------------------------------------------------------
    corrugated_total = add_numbers(corrugated_plants, corrugated_sheet_plants)
    grand_total = add_numbers(containerboard_mills, corrugated_total)

    # ------------------------------------------------------------------
    # Step-3  Persist the final answer for downstream evaluation
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(grand_total))


if __name__ == "__main__":
    main()
