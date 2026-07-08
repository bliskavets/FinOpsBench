import argparse, re, json, math

def extract_rental_expenses(text: str):
    """Return a dict mapping fiscal year (int) -> expense (float)"""
    # Search for the sentence that contains the phrase
    pattern_sentence = re.compile(r"rental expense[^.]*\.", re.IGNORECASE | re.DOTALL)
    sentence_match = pattern_sentence.search(text)
    if not sentence_match:
        raise ValueError("Could not locate rental expense sentence in the scenario description")

    sentence = sentence_match.group(0)

    # Extract all dollar figures from the sentence
    amounts = re.findall(r"\$\s*([\d,]+)", sentence)
    if len(amounts) < 3:
        raise ValueError("Expected at least three dollar amounts in rental expense sentence")

    # Convert to integers stripping commas
    figures = [int(x.replace(',', '')) for x in amounts]
    # According to the text order: fiscal 2004 , 2003 and 2002 respectively.
    years = [2004, 2003, 2002]
    expenses = dict(zip(years, figures))
    return expenses


def calculate_percentage_change(old: float, new: float) -> str:
    change = (new - old) / old * 100.0
    # Round to nearest whole percent
    rounded = int(round(change))
    # Ensure sign format like -6%
    return f"{rounded}%" if rounded < 0 else f"+{rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario description (truncated only necessary part for clarity)
    scenario_description = (
        "hologic , inc . notes to consolidated financial statements 2014 ( continued ) ( in thousands , except per share data ) future minimum lease payments under all the company 2019s operating leases are approximately as follows: . "
        "the company subleases a portion of its bedford facility and has received rental income of $ 277 , $ 410 and $ 682 for fiscal years 2004 , 2003 and 2002 , respectively , which has been recorded as an offset to rent expense in the accompanying statements of income . "
        "rental expense , net of sublease income , was approximately $ 4660 , $ 4963 , and $ 2462 for fiscal 2004 , 2003 and 2002 , respectively . "
        "9 . business segments and geographic information ..."
    )

    expenses = extract_rental_expenses(scenario_description)
    expense_2003 = expenses[2003]
    expense_2004 = expenses[2004]

    answer = calculate_percentage_change(expense_2003, expense_2004)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
