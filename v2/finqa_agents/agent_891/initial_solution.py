import argparse
import re
import textwrap

SCENARIO_TEXT = textwrap.dedent("""
advance auto parts , inc .
and subsidiaries notes to the consolidated financial statements 2013 ( continued ) december 29 , 2007 , december 30 , 2006 and december 31 , 2005 ( in thousands , except per share data ) 11 .
stock repurchase program : during fiscal 2007 , the company's board of directors authorized a new stock repurchase program of up to $ 500000 of the company's common stock plus related expenses .
the new program cancelled and replaced the remaining portion of the previous $ 300000 stock repurchase program .
the program allows the company to repurchase its common stock on the open market or in privately negotiated transactions from time to time in accordance with the requirements of the securities and exchange commission .
during fiscal 2007 , the company repurchased 8341 shares of common stock at an aggregate cost of $ 285869 , or an average price of $ 34.27 per share , of which 1330 shares of common stock were repurchased under the previous $ 300000 stock repurchase program .
as of december 29 , 2007 , 77 shares have been repurchased at an aggregate cost of $ 2959 and remained unsettled .
during fiscal 2007 , the company retired 6329 shares previously repurchased under the stock repurchase programs .
at december 29 , 2007 , the company had $ 260567 remaining under the current stock repurchase program .
subsequent to december 29 , 2007 , the company repurchased 4563 shares of common stock at an aggregate cost of $ 155350 , or an average price of $ 34.04 per share .
during fiscal 2006 , the company retired 5117 shares of common stock which were previously repurchased under the company 2019s prior stock repurchase program .
these shares were repurchased during fiscal 2006 and fiscal 2005 at an aggregate cost of $ 192339 , or an average price of $ 37.59 per share .
12 .
""")


def extract_average_price(text: str, fiscal_year: str) -> float:
    """Extract the *first* average share-price (float) that is associated with
    the supplied fiscal year. Works sentence-by-sentence so that we skip any
    sentences which mention the year but do **not** disclose an average price.
    """
    # rudimentary sentence split
    sentences = re.split(r"\.\s+", text)
    for sent in sentences:
        if f"fiscal {fiscal_year}" in sent.lower():
            # look for something that looks like "$ 34.27" (has a decimal)
            m = re.search(r"\$\s*([0-9]+\.[0-9]+)", sent)
            if m:
                return float(m.group(1))
    raise ValueError(f"Average price for fiscal {fiscal_year} not found")


def percentage_change(old: float, new: float) -> float:
    """Compute percentage change from *old* to *new*."""
    return (new - old) / old * 100.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer to")
    args = parser.parse_args()

    avg_price_2007 = extract_average_price(SCENARIO_TEXT, "2007")  # 34.27

    # The combined 2005/2006 average price (37.59) is disclosed in a sentence
    # tied to fiscal 2006, so we key off 2006.
    avg_price_2005_2006 = extract_average_price(SCENARIO_TEXT, "2006")  # 37.59

    pct = percentage_change(avg_price_2005_2006, avg_price_2007)
    answer = f"{round(pct, 1)}%"  # expected "-8.8%"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
