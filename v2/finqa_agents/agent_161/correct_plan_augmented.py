import argparse

from tools_augmented import (
    find_statement_id,
    get_statement_total_amount,
    get_category_amount_within_statement,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of professional fees within 2013 re-organisation costs using the augmented tool set.")
    parser.add_argument(
        "--output", required=True, help="Path where the computed answer should be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the specific statement row for the 2013 re-organisation
    # ------------------------------------------------------------------
    stmt_id = find_statement_id(2013, "reorganization")
    if stmt_id is None:
        raise RuntimeError("Could not locate the 2013 reorganisation statement in the DB.")

    # ------------------------------------------------------------------
    # 2) Retrieve the denominator (total re-organisation amount in millions)
    # ------------------------------------------------------------------
    total_amount = get_statement_total_amount(stmt_id)
    if total_amount is None:
        raise RuntimeError("Total amount for the 2013 reorganisation statement is missing.")

    # ------------------------------------------------------------------
    # 3) Retrieve the numerator (professional fees amount in millions)
    # ------------------------------------------------------------------
    professional_fees = get_category_amount_within_statement(stmt_id, "professional fees")
    if professional_fees is None:
        raise RuntimeError("Professional fees figure not found within 2013 reorganisation statement.")

    # ------------------------------------------------------------------
    # 4) Compute the percentage using the dedicated math helper tool
    # ------------------------------------------------------------------
    answer = calculate_percentage(part=professional_fees, whole=total_amount)

    # ------------------------------------------------------------------
    # 5) Persist answer to requested location
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
