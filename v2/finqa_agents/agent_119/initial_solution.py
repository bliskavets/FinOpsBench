import re, json, argparse, textwrap

def extract_2009_expense(text: str) -> float:
    """Search the scenario text for the 2009 amortization expense expressed in millions
    and return it as a float value in millions. Example pattern: "$ 7.4 million"""    
    # Regex looks for "$" optional spaces, number (with optional commas) and optional decimal, then "million"
    pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", re.IGNORECASE)
    matches = pattern.findall(text)
    if not matches:
        raise ValueError("Could not find the 2009 expense in text")
    # According to scenario, the first match in the sentence listing 2009, 2008, 2007 is 7.4
    # To be safe, we capture the list and pick the first number that appears before the word '2009'
    # We'll search manually for that sentence
    sentence_pattern = re.compile(r"amortization expense .*? fiscal 2009.*?\.", re.IGNORECASE | re.DOTALL)
    sentence_match = sentence_pattern.search(text)
    if sentence_match:
        sentence = sentence_match.group(0)
        nums_in_sentence = pattern.findall(sentence)
        if nums_in_sentence:
            return float(nums_in_sentence[0])  # first number corresponds to 2009
    # Fallback: return first match from the whole text
    return float(matches[0])

def extract_table_value(table_text: str, year: str) -> int:
    """Extract the expense value in the table for a given fiscal year.
    Assumes markdown-like table where first column is year and second is expense (with optional $ and spaces)."""
    # Split into lines and ignore first two header lines
    lines = [ln.strip() for ln in table_text.strip().splitlines() if ln.strip()]
    # remove header lines that contain '|-' pattern
    data_lines = [ln for ln in lines if '|' in ln and not set(ln.replace('|','').strip()).issubset({'-',' '})]
    for ln in data_lines:
        cols = [c.strip() for c in ln.strip('|').split('|')]
        if len(cols) < 2:
            continue
        fiscal_year, expense_text = cols[0], cols[1]
        if fiscal_year == year:
            # remove $ , spaces
            expense_clean = re.sub(r"[^0-9]", "", expense_text)
            return int(expense_clean)
    raise ValueError(f"Year {year} not found in table")

def main():
    scenario_text = textwrap.dedent("""
    intangible assets are amortized on a straight-line basis over their estimated useful lives or on an accelerated method of amortization that is expected to reflect the estimated pattern of economic use .
    the remaining amortization expense will be recognized over a weighted-average period of approximately 0.9 years .
    amortization expense from continuing operations , related to intangibles was $ 7.4 million , $ 9.3 million and $ 9.2 million in fiscal 2009 , 2008 and 2007 , respectively .
    the company expects annual amortization expense for these intangible assets to be: .

    ----
    Table:

    |fiscal years|amortization expense|
    |-|-|
    |2010|$ 5425|
    |2011|$ 1430|
    ----
    g .
    grant accounting certain of the company 2019s foreign subsidiaries have received various grants from governmental agencies .
    """)

    table_text = textwrap.dedent("""
    |fiscal years|amortization expense|
    |-|-|
    |2010|$ 5425|
    |2011|$ 1430|
    """)

    expense_2009_million = extract_2009_expense(scenario_text)
    expense_2010_thousands = extract_table_value(table_text, '2010')

    # Convert thousands to millions (assuming table values are in thousands)
    expense_2010_million = expense_2010_thousands / 1000.0

    growth_rate = (expense_2010_million - expense_2009_million) / expense_2009_million * 100.0

    # round to one decimal place following normal rounding rules
    growth_rate_rounded = round(growth_rate, 1)

    answer = f"{growth_rate_rounded}%"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file to write the answer")
    args = parser.parse_args()
    result = main()
    with open(args.output, 'w') as f:
        f.write(result)
