import sys
import re

SCENARIO = """
apple inc .
| 2016 form 10-k | 20 company stock performance the following graph shows a comparison of cumulative total shareholder return , calculated on a dividend reinvested basis , for the company , the s&p 500 index , the s&p information technology index and the dow jones u.s .
technology supersector index for the five years ended september 24 , 2016 .
the graph assumes $ 100 was invested in each of the company 2019s common stock , the s&p 500 index , the s&p information technology index and the dow jones u.s .
technology supersector index as of the market close on september 23 , 2011 .
note that historic stock price performance is not necessarily indicative of future stock price performance .
* $ 100 invested on 9/23/11 in stock or index , including reinvestment of dividends .
data points are the last day of each fiscal year for the company 2019s common stock and september 30th for indexes .
copyright a9 2016 s&p , a division of mcgraw hill financial .
all rights reserved .
copyright a9 2016 dow jones & co .
all rights reserved .
september september september september september september .

----
Table:

||september2011|september2012|september2013|september2014|september2015|september2016|
|-|-|-|-|-|-|-|
|apple inc .|$ 100|$ 166|$ 123|$ 183|$ 212|$ 213|
|s&p 500 index|$ 100|$ 130|$ 155|$ 186|$ 185|$ 213|
|s&p information technology index|$ 100|$ 132|$ 142|$ 183|$ 187|$ 230|
|dow jones u.s . technology supersector index|$ 100|$ 130|$ 137|$ 178|$ 177|$ 217|
----
.
"""


def extract_values_for_series(text: str, series_name: str):
    """Extract the six yearly dollar values for the given series from the markdown table."""
    # Find the line that starts with the series name followed by a pipe
    pattern = rf"\|\s*{re.escape(series_name)}\s*\|([^\n]+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Series '{series_name}' not found in the scenario text.")

    # The captured group contains values like: $ 100|$ 130|...|$ 217|
    fields = match.group(1).split('|')
    # Remove empty strings due to trailing pipe and strip whitespace
    fields = [f.strip() for f in fields if f.strip()]
    # Remove the leading '$' and possible commas/spaces, convert to int
    numbers = []
    for f in fields:
        num_str = f.replace('$', '').replace(',', '').strip()
        # Sometimes there might be spaces between $ and number (e.g., "$ 100")
        numbers.append(int(num_str))
    return numbers


def main():
    output_path = None
    if '--output' in sys.argv:
        idx = sys.argv.index('--output')
        if idx + 1 < len(sys.argv):
            output_path = sys.argv[idx + 1]

    series_name = 'dow jones u.s . technology supersector index'
    values = extract_values_for_series(SCENARIO, series_name)

    if len(values) < 2:
        raise ValueError('Not enough data points to compute return.')

    initial_value = values[0]
    final_value = values[-1]
    six_year_return_pct = round((final_value - initial_value) / initial_value * 100)
    answer = f"{six_year_return_pct}%"

    if output_path:
        with open(output_path, 'w') as f:
            f.write(answer)
    else:
        print(answer)


if __name__ == '__main__':
    main()