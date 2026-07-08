import argparse
import re

SCENARIO_TEXT = """
page 45 of 100 ball corporation and subsidiaries notes to consolidated financial statements 3 .
acquisitions latapack-ball embalagens ltda .
( latapack-ball ) in august 2010 , the company paid $ 46.2 million to acquire an additional 10.1 percent economic interest in its brazilian beverage packaging joint venture , latapack-ball , through a transaction with the joint venture partner , latapack s.a .
this transaction increased the company 2019s overall economic interest in the joint venture to 60.1 percent and expands and strengthens ball 2019s presence in the growing brazilian market .
as a result of the transaction , latapack-ball became a variable interest entity ( vie ) under consolidation accounting guidelines with ball being identified as the primary beneficiary of the vie and consolidating the joint venture .
latapack-ball operates metal beverage packaging manufacturing plants in tres rios , jacarei and salvador , brazil and has been included in the metal beverage packaging , americas and asia , reporting segment .
in connection with the acquisition , the company recorded a gain of $ 81.8 million on its previously held equity investment in latapack-ball as a result of required purchase accounting .
the following table summarizes the final fair values of the latapack-ball assets acquired , liabilities assumed and non- controlling interest recognized , as well as the related investment in latapack s.a. , as of the acquisition date .
the valuation was based on market and income approaches. .

noncontrolling interests $ ( 132.9 ) the customer relationships were identified as an intangible asset by the company and assigned an estimated life of 13.4 years .
the intangible asset is being amortized on a straight-line basis .
neuman aluminum ( neuman ) in july 2010 , the company acquired neuman for approximately $ 62 million in cash .
neuman had sales of approximately $ 128 million in 2009 ( unaudited ) and is the leading north american manufacturer of aluminum slugs used to make extruded aerosol cans , beverage bottles , aluminum collapsible tubes and technical impact extrusions .
neuman operates two plants , one in the united states and one in canada , which employ approximately 180 people .
the acquisition of neuman is not material to the metal food and household products packaging , americas , segment , in which its results of operations have been included since the acquisition date .

guangdong jianlibao group co. , ltd ( jianlibao ) in june 2010 , the company acquired jianlibao 2019s 65 percent interest in a joint venture metal beverage can and end plant in sanshui ( foshan ) , prc .
ball has owned 35 percent of the joint venture plant since 1992 .
ball acquired the 65 percent interest for $ 86.9 million in cash ( net of cash acquired ) and assumed debt , and also entered into a long-term supply agreement with jianlibao and one of its affiliates .
The company recorded equity earnings of $ 24.1 million , which was composed of equity earnings and a gain realized on the fair value of ball 2019s previous 35 percent equity investment as a result of required purchase accounting .
The purchase accounting was completed during the third quarter of 2010 .
The acquisition of the remaining interest is not material to the metal beverage packaging , americas and asia , segment. .
"""

def extract_price_and_percentage(text: str):
    """Extract the cash consideration (in million $) and the percentage interest acquired for the
    **June-2010 PRC joint-venture transaction**.

    The pattern we look for is the unique *65-percent* acquisition that was completed for
    $ 86.9 million.  We therefore first try to locate a fragment that contains the literal
    "65 percent" and a dollar figure measured in millions.  Falling back, we attempt a
    generic pattern search in case the wording changes slightly.
    """

    # 1.  Targeted search – this is very robust against other transactions in the text.
    targeted_pat = re.compile(
        r"65\s*percent[^$]{0,250}?\$\s*([0-9]+(?:\.[0-9]+)?)\s*million",
        flags=re.IGNORECASE | re.DOTALL,
    )
    m = targeted_pat.search(text)
    if m:
        price = float(m.group(1))
        return price, 65.0  # we already know the percentage from the literal match

    # ------------------------------------------------------------------
    # 2.  Generic fallback – try to find any sentence that contains *both*
    #     a percent figure and a $-million figure.
    # ------------------------------------------------------------------
    sentences = re.split(r"[\.!?]", text)
    for sent in sentences:
        if "$" in sent and "percent" in sent and "million" in sent:
            price_match = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", sent, re.IGNORECASE)
            percent_match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*percent", sent, re.IGNORECASE)
            if price_match and percent_match:
                price = float(price_match.group(1))
                percent = float(percent_match.group(1))
                # we want the 65-percent deal – return once we find it
                if abs(percent - 65.0) < 1e-6:
                    return price, percent

    raise ValueError("Could not locate the 65-percent PRC joint-venture acquisition in the text.")


def compute_implied_total_value(price_million: float, percent: float) -> float:
    """Compute the implied total value (in millions of USD) of the JV."""
    return price_million / (percent / 100.0)


def format_answer(value: float) -> str:
    """Format with one decimal place, trimming trailing .0 when appropriate."""
    formatted = f"{value:.1f}"
    return formatted.rstrip(".0") if formatted.endswith(".0") else formatted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    price, percent = extract_price_and_percentage(SCENARIO_TEXT)
    total_value = compute_implied_total_value(price, percent)
    answer = format_answer(total_value)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
