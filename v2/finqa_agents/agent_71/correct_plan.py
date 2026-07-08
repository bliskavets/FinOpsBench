import argparse
from pathlib import Path

from tools import (
    get_acquisition_purchase_price,
    get_goodwill_amount,
    get_customer_relationship_intangibles,
)


def compute_non_intangible_portion(acquisition_name: str) -> float:
    """Return the amount of the purchase price that is *not* goodwill nor
    customer-relationship intangibles for *acquisition_name*.
    All figures are expressed in millions of U.S. dollars and the result is
    rounded to one decimal place to mirror the disclosure format in the
    source document.
    """
    purchase_price = get_acquisition_purchase_price(acquisition_name)
    goodwill = get_goodwill_amount(acquisition_name)
    cust_rel_intangibles = get_customer_relationship_intangibles(acquisition_name)

    non_intangible = round(purchase_price - goodwill - cust_rel_intangibles, 1)
    return non_intangible


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the portion of the Star Pizza acquisition cost that is not goodwill or intangibles",
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    amount = compute_non_intangible_portion("Star Pizza")
    answer = f"$ {amount:.1f} million"

    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
