import argparse
import re


def extract_values(text: str):
    """Return the (2009 value, 2008 value) mentioned for the excess of
    current cost over LIFO cost.

    The sentence in the disclosure has the form
        "... the excess of current cost over lifo cost was approximately
        $ 50.0 million at january 30 , 2009 and $ 6.1 million at february 1 , 2008 ."

    To make the extraction resilient to unexpected newline/spacing issues we:
        1. Locate the first occurrence of the key phrase.
        2. Look ahead a generous window of characters (300) to capture the two
           dollar amounts that follow the phrase.
    """
    # 1️⃣ Locate phrase (case-insensitive)
    phrase = "excess of current cost over lifo cost"
    idx = text.lower().find(phrase)
    if idx == -1:
        raise ValueError("Key phrase not found in the scenario text.")

    # 2️⃣ Grab a window that *must* contain the two dollar amounts.
    window = text[idx : idx + 300]

    # 3️⃣ Extract dollar amounts within that window.
    dollar_pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)")
    numbers = dollar_pattern.findall(window)
    if len(numbers) < 2:
        raise ValueError("Could not locate both 2009 and 2008 dollar amounts.")

    # By narrative order, the first amount is 2009, the second is 2008.
    value_2009, value_2008 = map(float, numbers[:2])
    return value_2009, value_2008


def compute_percentage_change(new: float, old: float) -> float:
    """Compute the percentage change from *old* to *new*."""
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The scenario text is hard-coded for this initial (non-agent) solution.
    scenario_text = (
        "the contractual maturities of held-to-maturity securities as of january 30 , 2009 were in excess of three years and were $ 31.4 million at cost and $ 28.9 million at fair value , respectively .\n"
        "for the successor year ended january 30 , 2009 and period ended february 1 , 2008 , and the predecessor period ended july 6 , 2007 and year ended february 2 , 2007 , gross realized gains and losses on the sales of available-for-sale securities were not material .\n"
        "the cost of securities sold is based upon the specific identification method .\n"
        "merchandise inventories inventories are stated at the lower of cost or market with cost determined using the retail last-in , first-out ( 201clifo 201d ) method .\n"
        "under the company 2019s retail inventory method ( 201crim 201d ) , the calculation of gross profit and the resulting valuation of inventories at cost are computed by applying a calculated cost-to-retail inventory ratio to the retail value of sales at a department level .\n"
        "costs directly associated with warehousing and distribution are capitalized into inventory .\n"
        "the excess of current cost over lifo cost was approximately $ 50.0 million at january 30 , 2009 and $ 6.1 million at february 1 , 2008 .\n"
        "current cost is determined using the retail first-in , first-out method .\n"
        "the company 2019s lifo reserves were adjusted to zero at july 6 , 2007 as a result of the merger .\n"
        "the successor recorded lifo provisions of $ 43.9 million and $ 6.1 million during 2008 and 2007 , respectively .\n"
        "the predecessor recorded a lifo credit of $ 1.5 million in 2006 .\n"
        "in 2008 , the increased commodity cost pressures mainly related to food and pet products which have been driven by fruit and vegetable prices and rising freight costs .\n"
        "increases in petroleum , resin , metals , pulp and other raw material commodity driven costs also resulted in multiple product cost increases .\n"
        "the company intends to address these commodity cost increases through negotiations with its vendors and by increasing retail prices as necessary .\n"
        "on a quarterly basis , the company estimates the annual impact of commodity cost fluctuations based upon the best available information at that point in time .\n"
        "store pre-opening costs pre-opening costs related to new store openings and the construction periods are expensed as incurred .\n"
        "property and equipment property and equipment are recorded at cost .\n"
        "the company provides for depreciation and amortization on a straight-line basis over the following estimated useful lives: .\n"
        "land improvements 20 buildings 39-40 furniture fixtures and equipment 3-10 .\n"
        "improvements of leased properties are amortized over the shorter of the life of the applicable lease term or the estimated useful life of the asset. ."
    )

    v_2009, v_2008 = extract_values(scenario_text)
    pct_change = compute_percentage_change(v_2009, v_2008)

    # Round to nearest whole percent, per reporting convention.
    answer = f"{int(round(pct_change))}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()