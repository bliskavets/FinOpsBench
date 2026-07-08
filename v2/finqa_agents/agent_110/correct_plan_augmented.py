import argparse

from tools_augmented import (
    list_all_entities,
    get_consolidated_entity_ids,
    get_year_end_unrecognized_tax_balance,
    calculate_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute net change in unrecognized tax benefits from 2015 to 2016 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File to write the final numeric answer")
    parser.add_argument(
        "--db_path", default=None, help="Optional custom path to the augmented synthetic DB"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which entity/entities represent consolidated figures.
    # ------------------------------------------------------------------
    consolidated_ids = get_consolidated_entity_ids(db_path=args.db_path)
    if not consolidated_ids:
        raise RuntimeError("No consolidated entity found in the database; cannot proceed.")

    # For the purpose of this question there should be exactly one consolidated
    # entity ("AES Consolidated"), but we handle the general case by summing
    # across all consolidated IDs.
    # ------------------------------------------------------------------
    # 2. Obtain the year-end balances for 2015 and 2016 for *each* consolidated
    #    entity ID and aggregate them (aggregation step is an additional hop).
    # ------------------------------------------------------------------
    balance_2016_total = 0
    balance_2015_total = 0
    for ent_id in consolidated_ids:
        bal_2016 = get_year_end_unrecognized_tax_balance(ent_id, 2016, db_path=args.db_path)
        bal_2015 = get_year_end_unrecognized_tax_balance(ent_id, 2015, db_path=args.db_path)
        balance_2016_total += bal_2016
        balance_2015_total += bal_2015

    # ------------------------------------------------------------------
    # 3. Calculate the net change using the dedicated arithmetic helper.
    # ------------------------------------------------------------------
    net_change = calculate_difference(balance_2016_total, balance_2015_total)

    # ------------------------------------------------------------------
    # 4. Persist answer as plain text (no extra whitespace/newlines).
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(net_change))


if __name__ == "__main__":
    main()