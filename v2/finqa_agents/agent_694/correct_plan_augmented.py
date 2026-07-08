import argparse
from pathlib import Path

# Import *only* the officially exposed helpers from the augmented tool-set
from tools_augmented import (
    list_hedge_types,
    list_contracts_for_type,
    get_contract_notional_year,
    convert_to_billions,
)

# ────────────────────────────────────────────────────────────────────────────────
# Domain-flavoured helpers                                                        
# ────────────────────────────────────────────────────────────────────────────────

def percentage_change(new: float, old: float) -> float:
    """Return the percentage change from *old* to *new*."""
    return (new - old) / old * 100.0


def aggregate_notional_billions(hedge_type: str, year: int) -> float:
    """Aggregate *all* contract notionals for a hedge category and year.

    We purposefully *do not* rely on the convenience helper that already exists
    in ``tools_augmented`` because we want the deterministic plan to mirror the
    multi-hop reasoning that an agent is expected to perform:

        1.   discover all contracts for the hedge type,
        2.   fetch each contract’s notional for the desired year (if any),
        3.   convert units to billions, and finally
        4.   sum them up.
    """

    total_bil = 0.0
    for contract in list_contracts_for_type(hedge_type):
        try:
            value, unit = get_contract_notional_year(contract, year)
        except ValueError:
            # The contract simply did not exist / had no open position that year.
            continue
        total_bil += convert_to_billions(value, unit)
    return total_bil


# ────────────────────────────────────────────────────────────────────────────────
# Main deterministic solution                                                     
# ────────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where answer will be written")
    args = parser.parse_args()

    # 1️⃣  Identify the relevant hedge category.
    hedge_types = list_hedge_types()
    if "foreign_currency" not in hedge_types:
        raise RuntimeError("Augmented DB does not contain foreign-currency hedge data")
    hedge_type = "foreign_currency"

    # 2️⃣  Aggregate notionals for the two comparison years.
    total_2012 = aggregate_notional_billions(hedge_type, 2012)
    total_2011 = aggregate_notional_billions(hedge_type, 2011)

    # 3️⃣  Compute %-change.
    pct = percentage_change(total_2012, total_2011)

    answer = f"{pct:.1f}%"  # One decimal place, e.g. "-23.5%"

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
