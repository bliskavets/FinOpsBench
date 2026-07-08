import argparse
from decimal import Decimal

# Preferred (augmented) tool-chain
from tools_augmented import (
    company_overview,
    list_exchanges_for_date,
    get_closing_price,
    get_holders_count,
    compute_market_value as format_market_value,
)

# Fallback (minimal) tool-chain – used if the augmented schema is unavailable
from tools import (
    fetch_closing_price_on_date,
    fetch_holders_of_record_on_date,
)


# ---------------------------------------------------------------------------
# Robust deterministic plan
# ---------------------------------------------------------------------------

def solve(symbol: str, date: str) -> str:
    """Return the market value for *symbol* on *date*.

    The function **first** attempts to follow the *augmented* multi-hop plan
    that relies on the richer schema (tables with *exchange_id*, holder
    *categories*, etc.).  If that path fails because the database has only
    the *minimal* schema, it gracefully falls back to a simpler two-hop
    strategy that uses the original helper tools.
    """
    # ---------------------------------------------------------------------
    # Attempt the augmented multi-hop pathway
    # ---------------------------------------------------------------------
    try:
        # 1. Sanity-check that the ticker exists (raises if unknown).
        company_overview(symbol)

        # 2. Enumerate exchanges trading the stock on the given date.
        exchanges = list_exchanges_for_date(symbol, date)
        if not exchanges:
            raise ValueError("No exchanges found – trigger fallback")
        exchange_name = exchanges[0]  # deterministic pick

        # 3. Retrieve closing price for that (symbol, exchange, date).
        closing_price = get_closing_price(symbol, exchange_name, date)

        # 4. Obtain holders-of-record.
        holders_count = get_holders_count(symbol, "record", date)

        # 5. Compute and format market value.
        return format_market_value(Decimal(str(closing_price)), holders_count)

    except Exception:
        # -----------------------------------------------------------------
        # Minimal schema fallback (single company/date rows, no exchanges).
        # -----------------------------------------------------------------
        closing_price = fetch_closing_price_on_date(symbol, date)
        holders_count = fetch_holders_of_record_on_date(symbol, date)
        return format_market_value(Decimal(str(closing_price)), holders_count)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    parser = argparse.ArgumentParser(description="Compute market value using a resilient plan.")
    parser.add_argument("--output", required=True, help="File to write the answer string")
    args = parser.parse_args()

    # Benchmark parameters (fixed for the task)
    symbol = "MKTX"
    date = "2015-02-20"

    answer = solve(symbol, date)

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
