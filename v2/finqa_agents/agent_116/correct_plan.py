import argparse
from tools import (
    list_investment_entities,
    get_first_year_return,
)


def find_lowest_first_year_return() -> str:
    """Return the lowest first-year return across all entities as a percentage string."""
    entities = list_investment_entities()
    if not entities:
        raise RuntimeError("No entities found in the investment database.")

    lowest_return = None  # type: float | None

    for ent in entities:
        first_year_ret = get_first_year_return(ent)  # already in percentage form (e.g., 14.0)
        if lowest_return is None or first_year_ret < lowest_return:
            lowest_return = first_year_ret

    # Convert to the desired string representation, e.g. 14%
    lowest_percent_int = round(lowest_return)
    return f"{lowest_percent_int}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the lowest first-year investment return.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = find_lowest_first_year_return()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
