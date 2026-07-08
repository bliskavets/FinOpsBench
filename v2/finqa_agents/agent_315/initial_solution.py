import argparse, re, sys, json, textwrap

def extract_before_after(text: str):
    """Search the MD&A scenario text for the first pair of numbers that appear in a
    clause of the form:
        'increased earnings from continuing operations before income taxes by $ X million , $ Y million after tax'
    or
        'decreased earnings ...'
    Return the numeric X and Y as floats.
    """
    # Normalise whitespaces to ease regex matching
    cleaned = re.sub(r"\s+", " ", text)

    # Regex to capture patterns like "$ 173 million , $ 113 million after tax"
    pattern = re.compile(
        r"(?:increased|decreased) earnings from continuing operations before income taxes by \$ ([0-9.,]+) million , \$ ([0-9.,]+) million after tax",
        re.IGNORECASE,
    )

    match = pattern.search(cleaned)
    if not match:
        raise ValueError("Could not locate the before/after tax figures in the provided scenario text.")

    before_tax_str, after_tax_str = match.groups()

    def to_number(s: str) -> float:
        # Remove commas which might exist in thousands separators
        return float(s.replace(",", ""))

    return to_number(before_tax_str), to_number(after_tax_str)


def compute_tax_percentage(before_tax: float, after_tax: float) -> float:
    """Compute the effective tax percentage given earnings before and after tax."""
    tax_amount = before_tax - after_tax
    percentage = (tax_amount / before_tax) * 100
    # Round to one decimal as in the expected answer (34.7%)
    return round(percentage, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute tax percentage from MD&A scenario text.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()

    # The provided scenario description including the explanatory footnotes (truncated for brevity in docstring)
    SCENARIO_TEXT = textwrap.dedent(
        """
        page 74 notes to five year summary ( a ) includes the effects of items not considered in senior management 2019s assessment of the operating performance of the corporation 2019s business segments ( see the section , 201cresults of operations 201d in management 2019s discussion and analysis of financial condition and results of operations ( md&a ) ) which , on a combined basis , increased earnings from continuing operations before income taxes by $ 173 million , $ 113 million after tax ( $ 0.25 per share ) .
        ( b ) includes the effects of items not considered in senior management 2019s assessment of the operating performance of the corporation 2019s business segments ( see the section , 201cresults of operations 201d in md&a ) which , on a combined basis , decreased earnings from continuing operations before income taxes by $ 215 million , $ 154 million after tax ( $ 0.34 per share ) .
        also includes a reduction in income tax expense resulting from the closure of an internal revenue service examination of $ 144 million ( $ 0.32 per share ) .
        these items reduced earnings by $ 10 million after tax ( $ 0.02 per share ) .
        ( c ) includes the effects of items not considered in senior management 2019s assessment of the operating performance of the corporation 2019s business segments ( see the section , 201cresults of operations 201d in md&a ) which , on a combined basis , decreased earnings from continuing operations before income taxes by $ 153 million , $ 102 million after tax ( $ 0.22 per share ) .
        ( d ) includes the effects of items not considered in senior management 2019s assessment of the operating performance of the corporation 2019s business segments which , on a combined basis , decreased earnings from continuing operations before income taxes by $ 1112 million , $ 632 million after tax ( $ 1.40 per share ) .
        in 2002 , the corporation adopted fas 142 which prohibits the amortization of goodwill .
        ( e ) includes the effects of items not considered in senior management 2019s assessment of the operating performance of the corporation 2019s business segments which , on a combined basis , decreased earnings from continuing operations before income taxes by $ 973 million , $ 651 million after tax ( $ 1.50 per share ) .
        also includes a gain from the disposal of a business and charges for the corporation 2019s exit from its global telecommunications services business which is included in discontinued operations and which , on a combined basis , increased the net loss by $ 1 billion ( $ 2.38 per share ) .
        """
    )

    before_tax, after_tax = extract_before_after(SCENARIO_TEXT)
    tax_pct = compute_tax_percentage(before_tax, after_tax)
    answer = f"{tax_pct}%"

    # Write answer to specified output path
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
