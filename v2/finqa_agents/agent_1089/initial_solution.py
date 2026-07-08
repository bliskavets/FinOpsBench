import argparse
import re


def extract_2015_repurchases(text: str):
    """Return (amount_in_billions, shares_in_millions) for the *2015* repurchase.

    Strategy:
        1. Locate the sentence that talks about the 2015 & 2014 share-repurchase activity
           (it contains the phrase "during 2015 and 2014" and the word "repurchase").
        2. Inside that sentence four numeric tokens appear in *order*:
              • 2015 cash outflow (billions)
              • 2014 cash outflow (billions)
              • 2015 shares repurchased (millions)
              • 2014 shares repurchased (millions)
        3. Pick the first *billions* value and the first *millions* value.
    """
    # Collapse whitespace to make regex simpler, but keep sentence boundaries for splitting.
    clean_text = re.sub(r"\s+", " ", text.lower())

    # Split into sentences using '.' – the disclosure is narrative and this is good enough here.
    sentences = [s.strip() for s in clean_text.split('.') if s.strip()]

    target_sentence = None
    for sent in sentences:
        if 'during 2015' in sent and 'repurchase' in sent:
            target_sentence = sent
            break

    if target_sentence is None:
        raise ValueError("Could not find the 2015/2014 repurchase sentence.")

    # Extract all monetary amounts expressed in billions that are preceded by a '$'.
    bill_pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion")
    amounts_bil = [float(x) for x in bill_pattern.findall(target_sentence)]

    # Extract all share amounts expressed in millions that are followed by 'million'
    share_pattern = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*million")
    shares_mil_candidates = [float(x) for x in share_pattern.findall(target_sentence)]

    # Defensive filtering: the first two numeric tokens correspond to *cash* amounts, the
    # next two correspond to *shares*.  However, depending on tokenisation small numbers
    # (e.g., the year 2014) might also match; we therefore only keep those that come after
    # the word 'repurchase'.
    after_repurchase_part = target_sentence.split('repurchase', 1)[1]
    shares_mil = [float(x) for x in share_pattern.findall(after_repurchase_part)]

    if len(amounts_bil) < 1 or len(shares_mil) < 1:
        raise ValueError("Failed to parse the required numeric values from the sentence: " + target_sentence)

    # First element in each list corresponds to 2015.
    return amounts_bil[0], shares_mil[0]


def compute_average_price(amount_bil: float, shares_mil: float) -> float:
    """Compute and round the average repurchase price (USD per share)."""
    total_dollars = amount_bil * 1_000_000_000  # billions → dollars
    total_shares = shares_mil * 1_000_000       # millions → shares
    avg_price = total_dollars / total_shares
    return round(avg_price, 1)  # one-decimal-place, per the provided answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Full narrative (same as provided in the problem statement – the agent will *not*
    # see the table, but our deterministic extractor needs the text).
    scenario_text = """
    contributions and expected benefit payments the funding of our qualified defined benefit pension plans is determined in accordance with erisa , as amended by the ppa , and in a manner consistent with cas and internal revenue code rules .
    there were no contributions to our legacy qualified defined benefit pension plans during 2016 .
    we do not plan to make contributions to our legacy pension plans in 2017 because none are required using current assumptions including investment returns on plan assets .
    we made $ 23 million in contributions during 2016 to our newly established sikorsky pension plan and expect to make $ 45 million in contributions to this plan during 2017 .
    the following table presents estimated future benefit payments , which reflect expected future employee service , as of december 31 , 2016 ( in millions ) : .
    defined contribution plans we maintain a number of defined contribution plans , most with 401 ( k ) features , that cover substantially all of our employees .
    under the provisions of our 401 ( k ) plans , we match most employees 2019 eligible contributions at rates specified in the plan documents .
    our contributions were $ 617 million in 2016 , $ 393 million in 2015 and $ 385 million in 2014 , the majority of which were funded in our common stock .
    our defined contribution plans held approximately 36.9 million and 40.0 million shares of our common stock as of december 31 , 2016 and 2015 .
    note 12 2013 stockholders 2019 equity at december 31 , 2016 and 2015 , our authorized capital was composed of 1.5 billion shares of common stock and 50 million shares of series preferred stock .
    of the 290 million shares of common stock issued and outstanding as of december 31 , 2016 , 289 million shares were considered outstanding for consolidated balance sheet presentation purposes ; the remaining shares were held in a separate trust .
    of the 305 million shares of common stock issued and outstanding as of december 31 , 2015 , 303 million shares were considered outstanding for consolidated balance sheet presentation purposes ; the remaining shares were held in a separate trust .
    no shares of preferred stock were issued and outstanding at december 31 , 2016 or 2015 .
    repurchases of common stock during 2016 , we repurchased 8.9 million shares of our common stock for $ 2.1 billion .
    during 2015 and 2014 , we paid $ 3.1 billion and $ 1.9 billion to repurchase 15.2 million and 11.5 million shares of our common stock .
    on september 22 , 2016 , our board of directors approved a $ 2.0 billion increase to our share repurchase program .
    inclusive of this increase , the total remaining authorization for future common share repurchases under our program was $ 3.5 billion as of december 31 , 2016 .
    as we repurchase our common shares , we reduce common stock for the $ 1 of par value of the shares repurchased , with the excess purchase price over par value recorded as a reduction of additional paid-in capital .
    due to the volume of repurchases made under our share repurchase program , additional paid-in capital was reduced to zero , with the remainder of the excess purchase price over par value of $ 1.7 billion and $ 2.4 billion recorded as a reduction of retained earnings in 2016 and 2015 .
    we paid dividends totaling $ 2.0 billion ( $ 6.77 per share ) in 2016 , $ 1.9 billion ( $ 6.15 per share ) in 2015 and $ 1.8 billion ( $ 5.49 per share ) in 2014 .
    we have increased our quarterly dividend rate in each of the last three years , including a 10% ( 10 % ) increase in the quarterly dividend rate in the fourth quarter of 2016 .
    we declared quarterly dividends of $ 1.65 per share during each of the first three quarters of 2016 and $ 1.82 per share during the fourth quarter of 2016 ; $ 1.50 per share during each of the first three quarters of 2015 and $ 1.65 per share during the fourth quarter of 2015 ; and $ 1.33 per share during each of the first three quarters of 2014 and $ 1.50 per share during the fourth quarter of 2014. .
    """

    amount_bil, shares_mil = extract_2015_repurchases(scenario_text)
    avg_price = compute_average_price(amount_bil, shares_mil)

    with open(args.output, 'w') as f:
        f.write(str(avg_price))


if __name__ == '__main__':
    main()