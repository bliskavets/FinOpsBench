import argparse
import re

SCENARIO_TEXT = """
areas exceeding 14.1 million acres ( 5.7 million hectares ) .
products and brand designations appearing in italics are trademarks of international paper or a related company .
industry segment results industrial packaging demand for industrial packaging products is closely correlated with non-durable industrial goods production , as well as with demand for processed foods , poultry , meat and agricultural products .
in addition to prices and volumes , major factors affecting the profitability of industrial packaging are raw material and energy costs , freight costs , manufacturing efficiency and product mix .
industrial packaging net sales and operating profits include the results of the temple-inland packaging operations from the date of acquisition in february 2012 and the results of the brazil packaging business from the date of acquisition in january 2013 .
in addition , due to the acquisition of a majority share of olmuksa international paper sabanci ambalaj sanayi ve ticaret a.s. , ( now called olmuksan international paper or olmuksan ) net sales for our corrugated packaging business in turkey are included in the business segment totals beginning in the first quarter of 2013 and the operating profits reflect a higher ownership percentage than in previous years .
net sales for 2013 increased 12% ( 12 % ) to $ 14.8 billion compared with $ 13.3 billion in 2012 , and 42% ( 42 % ) compared with $ 10.4 billion in 2011 .
operating profits were 69% ( 69 % ) higher in 2013 than in 2012 and 57% ( 57 % ) higher than in 2011 .
excluding costs associated with the acquisition and integration of temple-inland , the divestiture of three containerboard mills and other special items , operating profits in 2013 were 36% ( 36 % ) higher than in 2012 and 59% ( 59 % ) higher than in 2011 .
benefits from the net impact of higher average sales price realizations and an unfavorable mix ( $ 749 million ) were offset by lower sales volumes ( $ 73 million ) , higher operating costs ( $ 64 million ) , higher maintenance outage costs ( $ 16 million ) and higher input costs ( $ 102 million ) .
additionally , operating profits in 2013 include costs of $ 62 million associated with the integration of temple-inland , a gain of $ 13 million related to a bargain purchase adjustment on the acquisition of a majority share of our operations in turkey , and a net gain of $ 1 million for other items , while operating profits in 2012 included costs of $ 184 million associated with the acquisition and integration of temple-inland , mill divestiture costs of $ 91 million , costs associated with the restructuring of our european packaging business of $ 17 million and a $ 3 million gain for other items .
industrial packaging .

north american industrial packaging net sales were $ 12.5 billion in 2013 compared with $ 11.6 billion in 2012 and $ 8.6 billion in 2011 .
operating profits in 2013 were $ 1.8 billion ( both including and excluding costs associated with the integration of temple-inland and other special items ) compared with $ 1.0 billion ( $ 1.3 billion excluding costs associated with the acquisition and integration of temple-inland and mill divestiture costs ) in 2012 and $ 1.1 billion ( both including and excluding costs associated with signing an agreement to acquire temple-inland ) in 2011 .
"""

# Regular expressions to capture the two required figures
# 1. Total industrial packaging net sales for 2013 (14.8 billion)
TOTAL_SALES_PATTERN = re.compile(r"net sales for 2013[^$]*\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", re.IGNORECASE)

# 2. North American industrial packaging net sales for 2013 (12.5 billion)
NA_SALES_PATTERN = re.compile(r"north american industrial packaging net sales were \$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", re.IGNORECASE)


def extract_sales(pattern: re.Pattern, text: str) -> float:
    """Extracts the first matching sales figure in billions as a float."""
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find sales figure using the provided pattern.")
    return float(match.group(1))


def compute_percentage(numerator: float, denominator: float) -> str:
    """Returns the rounded percentage string (e.g., '84%')."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    pct = round((numerator / denominator) * 100)
    return f"{pct}%"


def main(output_path: str):
    total_sales = extract_sales(TOTAL_SALES_PATTERN, SCENARIO_TEXT)
    na_sales = extract_sales(NA_SALES_PATTERN, SCENARIO_TEXT)
    answer = compute_percentage(na_sales, total_sales)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage of North American industrial packaging sales within total industrial packaging sales for 2013.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)