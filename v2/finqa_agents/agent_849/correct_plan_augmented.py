import argparse
from tools_augmented import (
    list_all_tickers,
    list_years_available,
    get_yearly_total_return_factors,
    multiply_factors,
)


START_YEAR = 2014  # first full calendar year after the $100 baseline on 2013-12-31
END_YEAR = 2018    # inclusive, matches the "five-year" horizon in the narrative


def _locate_required_tickers() -> tuple[str, str]:
    """Return (discb_ticker, sp500_ticker) discovered inside the DB."""
    tickers = [t.upper() for t in list_all_tickers()]
    try:
        discb_ticker = next(t for t in tickers if t == "DISCB")
        sp500_ticker = next(t for t in tickers if t == "SP500")
    except StopIteration as e:
        raise RuntimeError("Required tickers DISCB or SP500 not present in DB") from e
    return discb_ticker, sp500_ticker


def _cumulative_growth_factor(ticker: str, start_year: int, end_year: int) -> float:
    """Compute ∏ yearly_total_return_factor for the inclusive period."""
    # Defensive: verify the DB actually contains all required years so the
    # multiplication doesn’t silently ignore missing data.
    years_available = set(list_years_available(ticker))
    needed_years = set(range(start_year, end_year + 1))
    if not needed_years.issubset(years_available):
        missing = sorted(needed_years - years_available)
        raise ValueError(f"Ticker {ticker} lacks yearly data for: {missing}")

    factors_map = get_yearly_total_return_factors(ticker, start_year, end_year)
    # Ensure multiplication order is chronological for clarity (though the
    # product is commutative, this keeps it readable when debugging).
    ordered_factors = [factors_map[yr] for yr in sorted(factors_map)]
    return multiply_factors(ordered_factors)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1) Identify the tickers we care about inside the augmented DB.
    discb, sp500 = _locate_required_tickers()

    # 2) Compute cumulative growth factors for each over 2014-2018 inclusive.
    discb_growth = _cumulative_growth_factor(discb, START_YEAR, END_YEAR)
    sp500_growth = _cumulative_growth_factor(sp500, START_YEAR, END_YEAR)

    # 3) Compare: did DISCB beat ( > ) the S&P 500?
    answer = "yes" if discb_growth > sp500_growth else "no"

    # 4) Persist answer for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
