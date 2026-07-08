import argparse
from pathlib import Path

from tools_augmented import (
    get_purchase_price,
    get_intangible_category_names,
    sum_allocations_for_categories,
)

###############################################################################
# Business-logic helpers                                                      #
###############################################################################

def compute_non_intangible_portion(acquisition_name: str) -> float:
    """Return the portion of the *purchase price* for *acquisition_name* that
    is *not* allocated to goodwill or any other intangible asset category.

    The augmented tool-set does **not** expose a single function that gives the
    intangible total directly.  Instead, we must:
        1. Retrieve the list of allocation categories that are flagged as
           intangible.
        2. Sum the amounts allocated to those categories for the target
           acquisition.
        3. Subtract that intangible total from the overall purchase price.

    The result is rounded to one decimal place (matching the source
    disclosure’s precision) and returned as a *float* expressed in millions of
    U.S. dollars.
    """
    # 1️⃣  Identify all intangible allocation categories.
    intangible_categories = get_intangible_category_names()

    # 2️⃣  Aggregate Star Pizza’s allocations that fall into those categories.
    intangible_total = sum_allocations_for_categories(acquisition_name, intangible_categories)

    # 3️⃣  Fetch the gross purchase price and back-out the intangibles.
    purchase_price = get_purchase_price(acquisition_name)
    non_intangible_amount = round(purchase_price - intangible_total, 1)

    return non_intangible_amount

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Compute the portion of the Star Pizza acquisition cost that is NOT "
            "goodwill or other intangible assets using the *augmented* tool-set."
        )
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    amount = compute_non_intangible_portion("Star Pizza")
    answer = f"$ {amount:.1f} million"

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
