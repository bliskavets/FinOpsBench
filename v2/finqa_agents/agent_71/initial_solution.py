import argparse
import re
import textwrap

###############################################################################
# Helper functions
###############################################################################

def extract_number(pattern: str, text: str) -> float:
    """Return the *first* numeric capture group for *pattern* in *text*.
    The pattern **must** contain exactly one capture group for the number.
    Thousand-separating commas are silently removed before converting to float.
    Raises ValueError if the pattern is not found.
    """
    m = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    if m is None:
        raise ValueError(f"Pattern not found: {pattern}")
    num_str = m.group(1).replace(",", "")
    return float(num_str)


def compute_cash_portion_excluding_goodwill_and_intangibles(scenario: str) -> float:
    """Compute how much of the *Star Pizza* purchase price was **not** goodwill
    and other intangible assets.

    We follow the description:
        1. Identify the Star Pizza acquisition block.
        2. Extract (a) total purchase price, (b) customer-relationship intangibles
           amount, (c) goodwill amount.
        3. Return purchase_price − customer_relationship_intangibles − goodwill.
    """

    # ---------------------------------------------------------------------
    # 1️⃣  Patterns (scoped to the *Star Pizza* acquisition wording)
    # ---------------------------------------------------------------------
    purchase_price_pat = (
        r"star\s+pizza\s+acquisition.*?purchase price was \$\s*([0-9]+(?:\.[0-9]+)?)\s*million"
    )
    customer_rel_pat = (
        r"star\s+pizza\s+acquisition.*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*million of customer relationship"
    )
    goodwill_pat = (
        r"star\s+pizza\s+acquisition.*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*million of goodwill"
    )

    # ---------------------------------------------------------------------
    # 2️⃣  Extract figures
    # ---------------------------------------------------------------------
    purchase_price = extract_number(purchase_price_pat, scenario)
    customer_relationship = extract_number(customer_rel_pat, scenario)
    goodwill = extract_number(goodwill_pat, scenario)

    # ---------------------------------------------------------------------
    # 3️⃣  Compute residual cash portion (guarding against FP noise)
    # ---------------------------------------------------------------------
    residual = round(purchase_price - customer_relationship - goodwill, 1)
    return residual

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the portion of the Star Pizza purchase price that is NOT goodwill or other intangibles."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # In a real pipeline the scenario would be read from disk
    scenario_text = textwrap.dedent(
        """
        star pizza acquisition on march 13 , 2017 , we completed the star pizza acquisition .
        the transaction provided us with a leadership position in the fast growing small-run pizza box market and increases our vertical integration .
        the purchase price was $ 34.6 million , net of a $ 0.7 million working capital settlement .
        we have fully integrated the approximately 22000 tons of containerboard used by star pizza annually .
        we have included the financial results of the acquired assets since the date of the acquisition in our corrugated packaging segment .
        the purchase price allocation for the acquisition primarily included $ 24.8 million of customer relationship intangible assets and $ 2.2 million of goodwill .
        we are amortizing the customer relationship intangibles over 10 years based on a straight-line basis because the amortization pattern was not reliably determinable .
        the fair value assigned to goodwill is primarily attributable to buyer-specific synergies expected to arise after the acquisition ( e.g. , enhanced reach of the combined organization and other synergies ) , and the assembled work force .
        the goodwill and intangibles are amortizable for income tax purposes .
        """
    )

    residual_amount = compute_cash_portion_excluding_goodwill_and_intangibles(scenario_text)
    answer = f"$ {residual_amount:.1f} million"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
