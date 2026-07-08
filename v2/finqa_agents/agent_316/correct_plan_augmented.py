import argparse
from tools_augmented import (
    list_categories_by_classification,
    get_yearly_compensation,
    get_category_classification,
)


def percentage_stock_options_2018() -> str:
    """Return the percentage of 2018 stock-based compensation that is made up
    of stock-option expense.

    The calculation is performed in several conceptual “hops” that mirror how a
    reasoning agent might proceed using the exposed tool API:

    1. Ask which compensation *categories* are classified as "stock_based".
    2. Retrieve the 2018 *amount* for *each* of those categories and sum them
       to obtain the overall stock-based compensation for the year (denominator).
    3. Independently verify that the category "stock_options" is indeed part of
       the "stock_based" class (demonstrates an additional – albeit redundant –
       hop that an agent could make).
    4. Fetch the 2018 amount for "stock_options" (numerator).
    5. Compute the percentage, round to the nearest integer and format with a
       percent sign.
    """

    YEAR = 2018

    # ------------------------------------------------------------------
    # Hop 1 – discover relevant categories
    # ------------------------------------------------------------------
    stock_based_cats = list_categories_by_classification("stock_based")
    if not stock_based_cats:
        raise RuntimeError("Database returned no stock-based categories – cannot proceed.")

    # ------------------------------------------------------------------
    # Hop 2 – obtain 2018 dollar amounts for *each* stock-based category
    # ------------------------------------------------------------------
    total_stock_based_amount = 0.0
    for cat in stock_based_cats:
        amount = get_yearly_compensation(YEAR, cat)
        total_stock_based_amount += amount

    # ------------------------------------------------------------------
    # Hop 3 – (optional) sanity-check classification of stock options
    # ------------------------------------------------------------------
    if get_category_classification("stock_options") != "stock_based":
        raise RuntimeError("Unexpected classification for 'stock_options'.")

    # ------------------------------------------------------------------
    # Hop 4 – obtain numerator (stock-option amount for 2018)
    # ------------------------------------------------------------------
    stock_option_amount = get_yearly_compensation(YEAR, "stock_options")

    # ------------------------------------------------------------------
    # Hop 5 – compute percentage and format answer
    # ------------------------------------------------------------------
    pct = round(stock_option_amount / total_stock_based_amount * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute answer for augmented environment")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = percentage_stock_options_2018()

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()