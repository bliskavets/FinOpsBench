import argparse
from typing import Dict, List

# Import ONLY the public tool abstractions – we must not touch the DB directly.
from tools_augmented import (
    list_all_investment_names,
    get_ticker_for_investment,
    get_price_for_ticker_on_date,
    calculate_percentage_return,
)

# -------------------------------------------------------------
# Constants for the two dates that define the “first year” span.
# -------------------------------------------------------------
START_DATE = "2010-12-31"
END_DATE = "2011-12-31"


def build_name_to_ticker_map() -> Dict[str, str]:
    """Return a mapping investment name -> ticker using the dedicated tool."""
    mapping: Dict[str, str] = {}
    for name in list_all_investment_names():
        ticker = get_ticker_for_investment(name)
        mapping[name] = ticker
    return mapping


def compute_first_year_returns(name_to_ticker: Dict[str, str]) -> Dict[str, float]:
    """For every investment compute the % return between START_DATE and END_DATE."""
    returns: Dict[str, float] = {}
    for name, ticker in name_to_ticker.items():
        start_price = get_price_for_ticker_on_date(ticker, START_DATE)
        end_price = get_price_for_ticker_on_date(ticker, END_DATE)
        pct = calculate_percentage_return(start_price, end_price)
        returns[name] = pct
    return returns


def find_highest_return(returns: Dict[str, float]) -> float:
    if not returns:
        raise ValueError("No returns computed – database might be empty or dates missing.")
    # We only need the numeric highest value, not the investment name, for the final answer.
    return max(returns.values())


def format_pct(value: float) -> str:
    """Turn a float such as 62.0 into the string representation demanded (e.g. '62%')."""
    if value.is_integer():
        return f"{int(value)}%"
    # Otherwise keep one decimal place, strip any superfluous zeros.
    return f"{value:.1f}%".rstrip("0").rstrip(".") + "%"


def main(output_path: str):
    # Step-1: build name→ticker map (uses two different tools internally).
    name_to_ticker = build_name_to_ticker_map()

    # Step-2: compute returns for each investment (requires two DB calls per investment).
    returns = compute_first_year_returns(name_to_ticker)

    # Step-3: select the highest numeric return.
    highest_return = find_highest_return(returns)

    # Step-4: format the answer for human readability.
    answer = format_pct(highest_return)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the highest first-year return in the augmented DB.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()
    main(args.output)
