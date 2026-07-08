import argparse, re, sys, textwrap

SCENARIO_TEXT = textwrap.dedent("""
During the year ended December 31 , 2011 , we granted 354660 performance share units having a fair value based on our grant date closing stock price of $ 28.79 .
These units are payable in stock and are subject to certain financial performance criteria .
The fair value of these performance share unit awards is based on the grant date closing stock price of each respective award grant and will apply to the number of units ultimately awarded .
The number of shares ultimately issued for each award will be based on our financial performance as compared to peer group companies over the performance period and can range from zero to 200% ( 200 % ) .
As of December 31 , 2011 , estimated share payouts for outstanding non-vested performance share unit awards ranged from 150% ( 150 % ) to 195% ( 195 % ) .
For the legacy frontier performance share units assumed at July 1 , 2011 , performance is based on market performance criteria , which is calculated as the total shareholder return achieved by HollyFrontier stockholders compared with the average shareholder return achieved by an equally-weighted peer group of independent refining companies over a three-year period .
These share unit awards are payable in stock based on share price performance relative to the defined peer group and can range from zero to 125% ( 125 % ) of the initial target award .
These performance share units were valued at July 1 , 2011 using a Monte Carlo valuation model , which simulates future stock price movements using key inputs including grant date and measurement date stock prices , expected stock price performance , expected rate of return and volatility of our stock price relative to the peer group over the three-year performance period .
The fair value of these performance share units at July 1 , 2011 was $ 8.6 million .
Of this amount , $ 7.3 million relates to post-merger services and will be recognized ratably over the remaining service period through 2013 .
A summary of performance share unit activity and changes during the year ended December 31 , 2011 is presented below: .
""")

def extract_amounts(text: str):
    """Extract the two dollar amounts in millions needed for the calculation.
    Returns tuple(total_value_million, post_merger_value_million)
    """
    # Lowercase for easier matching
    lower = text.lower()

    # 1. Find the sentence containing "fair value of these performance share units at july 1"
    fair_regex = re.compile(r"fair value of these performance share units at july 1[^$.]*\$\s*([\d\.]+)\s*million")
    fair_match = fair_regex.search(lower)
    if not fair_match:
        raise ValueError("Could not find total fair value amount in scenario text.")
    total_value = float(fair_match.group(1))

    # 2. Find the sentence containing "relates to post-merger services"
    post_regex = re.compile(r"\$\s*([\d\.]+)\s*million[^.]*relates to post-merger services")
    post_match = post_regex.search(lower)
    if not post_match:
        raise ValueError("Could not find post-merger related amount in scenario text.")
    post_value = float(post_match.group(1))

    return total_value, post_value

def compute_percentage_not_post_merger(total, post):
    """Compute percentage of the value that does *not* relate to post-merger services."""
    non_post = total - post
    percentage = (non_post / total) * 100
    return percentage

def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing percentage of July 2011 performance shares that do NOT relate to post-merger services.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    total_value, post_value = extract_amounts(SCENARIO_TEXT)
    percentage = compute_percentage_not_post_merger(total_value, post_value)

    # Format to one decimal place as appears in the expected answer (15.1%)
    answer = f"{percentage:.1f}%"

    # Write the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()