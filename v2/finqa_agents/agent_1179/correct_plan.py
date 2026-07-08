import argparse
from tools import (
    get_symbol_for_series,
    get_symbol_for_index,
    get_price_on_date,
)


def compute_total_return(symbol: str, start_date: str, end_date: str) -> float:
    """Helper that pulls the start & end prices for *symbol* and returns the
    total return (percentage change) over the period.
    """
    p_start = get_price_on_date(symbol, start_date)
    p_end = get_price_on_date(symbol, end_date)

    if p_start is None or p_end is None:
        raise ValueError(f"Missing price data for {symbol} between {start_date} and {end_date}")

    return (p_end - p_start) / p_start


def main():
    # ------------------------------------------------------------------
    # 1) Resolve the relevant trading symbols through the helper tools
    # ------------------------------------------------------------------
    series_c_symbol = get_symbol_for_series("series c")  # -> DISCK according to mapping tool
    sp500_symbol = get_symbol_for_index("S&P 500")       # -> SP500 according to mapping tool

    if series_c_symbol is None or sp500_symbol is None:
        raise RuntimeError("Failed to resolve one of the symbols via mapping tools")

    # ------------------------------------------------------------------
    # 2) Pull the prices & compute total returns over the evaluation window
    #    2008-09-18  -> 2008-12-31 (dates derived from scenario description)
    # ------------------------------------------------------------------
    START_DATE = "2008-09-18"
    END_DATE = "2008-12-31"

    c_return = compute_total_return(series_c_symbol, START_DATE, END_DATE)
    sp_return = compute_total_return(sp500_symbol, START_DATE, END_DATE)

    # ------------------------------------------------------------------
    # 3) Compare the returns and format the Boolean answer as the expected
    #    yes/no string.
    # ------------------------------------------------------------------
    answer = "yes" if c_return > sp_return else "no"

    # ------------------------------------------------------------------
    # 4) CLI I/O handling – write answer to the designated output file
    # ------------------------------------------------------------------
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the computed answer should be stored")
    args = parser.parse_args()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()