import argparse
import re

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _get_sentence_containing(text: str, keyword: str) -> str:
    """Return the first *sentence* in *text* that contains *keyword* (case-insensitive)."""
    sentences = re.split(r"[.!?]\s+", text)
    keyword_lc = keyword.lower()
    for sent in sentences:
        if keyword_lc in sent.lower():
            return sent
    raise ValueError(f"No sentence containing '{keyword}' found.")


def extract_average_price(text: str) -> float:
    """Extract the 2019 share-repurchase statistics and compute the average price.

    The logic is:
      1. Isolate the sentence that talks about the fiscal-2019 repurchase.
      2. Within that sentence, extract (a) the # of shares repurchased (in millions)
         and (b) the aggregate cost (in millions of USD).
      3. Divide cost by shares to obtain the average price **per share**.
    """
    # 1️⃣  Locate the relevant sentence (robust to arbitrary whitespace / line-breaks)
    sent_2019 = _get_sentence_containing(text, "fiscal 2019")

    # 2️⃣  Pull the two required numbers (they both appear with the qualifier "million")
    shares_match = re.search(r"approximately\s+([0-9]*\.?[0-9]+)\s+million\s+shares", sent_2019, re.IGNORECASE)
    cost_match   = re.search(r"aggregate\s+cost\s+of\s+\$\s*([0-9]*\.?[0-9]+)\s+million", sent_2019, re.IGNORECASE)

    if not shares_match or not cost_match:
        raise ValueError("Could not locate the numerical data for fiscal-2019 repurchases.")

    shares_mil = float(shares_match.group(1))  # in millions of shares
    cost_mil   = float(cost_match.group(1))    # in millions of USD

    # 3️⃣  Average price (units cancel, giving USD / share)
    return cost_mil / shares_mil


# ---------------------------------------------------------------------------
# CLI entry-point (required by the autograder)
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Compute WestRock's average share-repurchase price for FY-2019.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # The scenario description (excerpt relevant to the calculation)
    scenario_text = (
        "westrock company notes to consolidated financial statements 2014 ( continued ) note 20 . "
        "stockholders 2019 equity capitalization our capital stock consists solely of common stock . "
        "holders of our common stock are entitled to one vote per share . "
        "our amended and restated certificate of incorporation also authorizes preferred stock , of which no shares have been issued . "
        "the terms and provisions of such shares will be determined by our board of directors upon any issuance of such shares in accordance with our certificate of incorporation . "
        "stock repurchase plan in july 2015 , our board of directors authorized a repurchase program of up to 40.0 million shares of our common stock , representing approximately 15% ( 15 % ) of our outstanding common stock as of july 1 , 2015 . "
        "the shares of our common stock may be repurchased over an indefinite period of time at the discretion of management . "
        "in fiscal 2019 , we repurchased approximately 2.1 million shares of our common stock for an aggregate cost of $ 88.6 million . "
        "in fiscal 2018 , we repurchased approximately 3.4 million shares of our common stock for an aggregate cost of $ 195.1 million . "
        "in fiscal 2017 , we repurchased approximately 1.8 million shares of our common stock for an aggregate cost of $ 93.0 million . "
        "as of september 30 , 2019 , we had remaining authorization under the repurchase program authorized in july 2015 to purchase approximately 19.1 million shares of our common stock ."
    )

    avg_price = extract_average_price(scenario_text)
    answer_str = f"{avg_price:.2f}"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()