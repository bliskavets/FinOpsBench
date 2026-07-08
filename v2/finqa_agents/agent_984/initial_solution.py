import re
import argparse

SCENARIO = """
of these options during fiscal 2010 , fiscal 2009 and fiscal 2008 was $ 240.4 million , $ 15.1 million and $ 100.6 mil- lion , respectively .
the total grant-date fair value of stock options that vested during fiscal 2010 , fiscal 2009 and fiscal 2008 was approximately $ 67.2 million , $ 73.6 million and $ 77.6 million , respectively .
proceeds from stock option exercises pursuant to employee stock plans in the company 2019s statement of cash flows of $ 216.1 million , $ 12.4 million and $ 94.2 million for fiscal 2010 , fiscal 2009 and fiscal 2008 , respectively , are net of the value of shares surrendered by employees in certain limited circumstances to satisfy the exercise price of options , and to satisfy employee tax obligations upon vesting of restricted stock or restricted stock units and in connection with the exercise of stock options granted to the company 2019s employees under the company 2019s equity compensation plans .
[... truncated other scenario text ...]
under the program , the company may repurchase outstanding shares of its common stock from time to time in the open market and through privately negotiated transactions .
unless terminated earlier by resolution of the company 2019s board of directors , the repurchase program will expire when the company has repurchased all shares authorized under the program .
as of october 30 , 2010 , the company had repurchased a total of approximately 116.0 million shares of its common stock for approximately $ 3948.2 million under this program .
an additional $ 51.8 million remains available for repurchase of shares under the current authorized program .
[...]"""


def extract_numbers(text):
    """Extract total shares (in million) and total dollars (in million) from the sentence."""
    # Regex that captures the pattern we care about
    pattern = (
        r"as of october 30\s*,?\s*2010[^\n\.]*?repurchased[^\n\.]*?approximately\s+([0-9]+(?:\.[0-9]+)?)\s+million\s+shares[^\n\.]*?approximately\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s+million"
    )
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not locate the required figures in the scenario description.")
    shares_mil = float(match.group(1))
    dollars_mil = float(match.group(2))
    return shares_mil, dollars_mil


def compute_average_share_price(shares_mil, dollars_mil):
    """Compute average share price given totals expressed in millions (dollars/shares)."""
    if shares_mil == 0:
        raise ZeroDivisionError("Total shares repurchased is zero, cannot compute average price.")
    return round(dollars_mil / shares_mil, 1)  # one decimal as in correct answer


def main():
    parser = argparse.ArgumentParser(description="Compute average share price of repurchased shares as of Oct 30, 2010.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    shares_mil, dollars_mil = extract_numbers(SCENARIO)
    avg_price = compute_average_share_price(shares_mil, dollars_mil)

    # Write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(avg_price))


if __name__ == "__main__":
    main()