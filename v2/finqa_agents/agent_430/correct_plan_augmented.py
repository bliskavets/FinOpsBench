import argparse
from tools_augmented import (
    list_statement_types,
    get_statement_id,
    list_item_codes,
    get_item_value,
    compute_net_income,
    get_net_income_direct,
)


def derive_net_income_2016() -> int:
    """Derive 2016 Net Income following the intended multi-hop chain.

    1. Discover what kinds of statements exist for 2016.
    2. Pick the GAAP statement (question implicitly refers to GAAP figures).
    3. Pull Operating Income (OPER_INC) and Income Tax Expense (TAX_EXP).
    4. Compute Net Income = Operating Income – Income Tax Expense.

    Returns
    -------
    int
        Net Income in *millions* (rounded to an integer), expected 3280.
    """
    # Step-1: enumerate statements for 2016 and assert GAAP is present.
    types_2016 = list_statement_types(2016)
    if "GAAP" not in [t.upper() for t in types_2016]:
        raise RuntimeError("GAAP statement for 2016 not found – database corrupted?")

    # Step-2: fetch the unique statement_id for the GAAP 2016 statement.
    stmt_id = get_statement_id(2016, "GAAP")
    if stmt_id is None:
        raise RuntimeError("Failed to obtain statement_id for GAAP 2016.")

    # Optional: sanity-check that NET_INC is *not* directly available (makes the
    # chain multi-hop). If it is, we intentionally ignore it to follow the
    # designed reasoning path.
    direct_net = get_net_income_direct(stmt_id)
    if direct_net is not None:
        # Still proceed with manual calculation to respect the intended chain.
        pass

    # Step-3: ensure the expected item codes exist and fetch their values.
    items = list_item_codes(stmt_id)
    required_codes = {"OPER_INC", "TAX_EXP"}
    if not required_codes.issubset(items):
        missing = required_codes - set(items)
        raise RuntimeError(f"Missing expected line-items: {missing}")

    oper_inc = get_item_value(stmt_id, "OPER_INC")
    tax_exp = get_item_value(stmt_id, "TAX_EXP")

    # Step-4: arithmetic.
    return compute_net_income(oper_inc, tax_exp)


def main():
    parser = argparse.ArgumentParser(
        description="Compute 2016 Net Income using augmented tool-chain.")
    parser.add_argument("--output", required=True, help="File to write answer")
    args = parser.parse_args()

    answer = derive_net_income_2016()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
