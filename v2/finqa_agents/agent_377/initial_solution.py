import argparse
import re
import textwrap


def extract_award_intrinsic_values(text: str):
    """Locate the sentence that discusses the *intrinsic value* of
    incentive/performance unit awards vested in 2016-2014 and return the list
    of monetary values (in billions of USD) mentioned there.

    The original attempt failed because it naïvely split the paragraph on every
    period (".") which also sliced the numeric tokens such as ``.1`` and ``.2``
    and therefore destroyed the monetary patterns we were looking for.  This
    revised version avoids that pitfall by:

    1. Grabbing a *substring* that starts at the key phrase
       ("total intrinsic value of incentive/performance unit …") and extends a
       reasonable number of characters forward, and
    2. Extracting every pattern that looks like ``$ .1 billion`` or
       ``$ 0.2 billion`` from that substring.
    """

    # 1️⃣  Find the beginning of the relevant disclosure
    start_phrase = 'total intrinsic value of incentive/performance unit'
    idx = text.lower().find(start_phrase)
    if idx == -1:
        raise ValueError("Could not find the disclosure that contains the intrinsic values.")

    # 2️⃣  Heuristic slice: we only need ~300 chars to encompass the whole sentence
    snippet = text[idx: idx + 300]

    # 3️⃣  Extract the numbers (e.g., .1, 0.2, 1.5, etc.) that precede the word "billion"
    pattern = r"\$\s*([0-9]*\.?[0-9]+)\s+billion"
    values = re.findall(pattern, snippet, flags=re.IGNORECASE)
    if not values:
        raise ValueError("No billion-denominated figures found in the disclosure snippet.")

    return [float(v) for v in values]


def compute_answer(text: str) -> str:
    """Return the *total* intrinsic value (in billions) as a string without a
    leading zero (e.g., ``.4`` instead of ``0.4``).
    """
    values = extract_award_intrinsic_values(text)
    total = sum(values)
    answer = f"{total:.10g}"  # suppress scientific notation while keeping precision
    # Drop a leading zero to match the formatting style used in the 10-K excerpt
    if answer.startswith('0'):
        answer = answer[1:]
    return answer


def main():
    parser = argparse.ArgumentParser(description="Initial solution that derives the correct answer from the scenario text.")
    parser.add_argument('--output', required=True, help='Path to the output file to write the answer.')
    args = parser.parse_args()

    # The scenario narrative (the table itself is irrelevant for this particular query)
    scenario_text = textwrap.dedent("""
        at december 31 , 2015 and 2014 , options for 5 million and 6 million shares of common stock were exercisable at a weighted-average price of $ 55.42 and $ 56.21 , respectively .
        the total intrinsic value of options exercised was approximately $ .1 billion during 2016 , 2015 and 2014 .
        cash received from option exercises under all incentive plans for 2016 , 2015 and 2014 was approximately $ .1 billion , $ .1 billion and $ .2 billion , respectively .
        the tax benefit realized from option exercises under all incentive plans was insignificant for 2016 , 2015 and 2014 .
        shares of common stock available during the next year for the granting of options and other awards under the incentive plans were approximately 39 million shares at december 31 , 2016 .
        total shares of pnc common stock authorized for future issuance under all equity compensation plans totaled approximately 40 million shares at december 31 , 2016 .
        during 2016 , we issued approximately 2 million common shares from treasury stock in connection with stock option exercise activity .
        as with past exercise activity , we currently intend to utilize primarily treasury stock for any future stock option exercises .
        incentive/performance unit awards and restricted share/restricted share unit awards the fair value of nonvested incentive/performance unit awards and restricted share/restricted share unit awards is initially determined based on prices not less than the market value of our common stock on the date of grant with a reduction for estimated forfeitures .
        the value of certain incentive/ performance unit awards is subsequently remeasured based on the achievement of one or more financial and other performance goals .
        additionally , certain incentive/ performance unit awards require subsequent adjustment to their current market value due to certain discretionary risk review triggers .
        the weighted-average grant date fair value of incentive/ performance unit awards and restricted share/restricted share unit awards granted in 2016 , 2015 and 2014 was $ 78.37 , $ 91.57 and $ 80.79 per share , respectively .
        the total intrinsic value of incentive/performance unit and restricted share/ restricted share unit awards vested during 2016 , 2015 and 2014 was approximately $ .1 billion , $ .2 billion and $ .1 billion , respectively .
        we recognize compensation expense for such awards ratably over the corresponding vesting and/or performance periods for each type of program .
        table 78 : nonvested incentive/performance unit awards and restricted share/restricted share unit awards 2013 rollforward ( a ) shares in millions nonvested incentive/ performance units shares weighted- average date fair nonvested restricted share/ restricted weighted- average grant date fair value .
    """)

    answer = compute_answer(scenario_text)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()