import argparse, re, json, sys, textwrap, os

def extract_numbers(text):
    # regex patterns to capture needed numbers
    # 1) days exceeding $210m
    m_exceed = re.search(r"(\d+)\s+days\s+exceeding\s*\$\s*210", text, re.IGNORECASE)
    # 2) total trading days
    m_total = re.search(r"out\s+of\s+(\d+)\s+days", text, re.IGNORECASE)
    if not (m_exceed and m_total):
        raise ValueError("Unable to locate required figures in the scenario text.")
    exceed_days = int(m_exceed.group(1))
    total_days = int(m_total.group(1))
    return exceed_days, total_days

def compute_percentage(exceed_days, total_days):
    return round(exceed_days / total_days * 100, 1)  # one decimal place as in 4.6%

SCENARIO_TEXT = textwrap.dedent("""
management 2019s discussion and analysis 144 jpmorgan chase & co./2010 annual report compared with $ 57 million for 2009 .
decreases in cio and mort- gage banking var for 2010 were again driven by the decline in market volatility and position changes .
... (text truncated for brevity in code snippet) ...
market risk 2013related revenue excludes gains and losses from dva .
The following histogram illustrates the daily market risk 2013related gains and losses for ib , cio and mortgage banking positions for 2010 .
The chart shows that the firm posted market risk 2013related gains on 248 out of 261 days in this period , with 12 days exceeding $ 210 million .
The inset graph looks at those days on which the firm experienced losses and depicts the amount by which the 95% ( 95 % ) confidence-level var ex- ceeded the actual loss on each of those days .
During 2010 , losses were sustained on 13 days , none of which exceeded the var measure .
""")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    exceed_days, total_days = extract_numbers(SCENARIO_TEXT)
    percent = compute_percentage(exceed_days, total_days)
    answer = f"{percent}%"

    # Write answer
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
