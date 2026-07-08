import argparse
import re

# Scenario description as provided (without the table – the values we need are in the narrative)
SCENARIO = (
    "shareholder value award program svas are granted to officers and management and are payable in shares of our common stock . "
    "the number of shares actually issued , if any , varies depending on our stock price at the end of the three-year vesting period compared to pre-established target stock prices . "
    "we measure the fair value of the sva unit on the grant date using a monte carlo simulation model . "
    "the model utilizes multiple input variables that determine the probability of satisfying the market condition stipulated in the award grant and calculates the fair value of the award . "
    "expected volatilities utilized in the model are based on implied volatilities from traded options on our stock , historical volatility of our stock price , and other factors . "
    "similarly , the dividend yield is based on historical experience and our estimate of future dividend yields . "
    "the risk-free interest rate is derived from the u.s . treasury yield curve in effect at the time of grant . "
    "the weighted-average fair values of the sva units granted during the years ended december 31 , 2018 , 2017 , and 2016 were $ 48.51 , $ 66.25 , and $ 48.68 , respectively , determined using the following assumptions: . "
    "pursuant to this program , approximately 0.7 million shares , 1.1 million shares , and 1.0 million shares were issued during the years ended december 31 , 2018 , 2017 , and 2016 , respectively . "
    "approximately 1.0 million shares are expected to be issued in 2019 . "
    "as of december 31 , 2018 , the total remaining unrecognized compensation cost related to nonvested svas was $ 55.7 million , which will be amortized over the weighted-average remaining requisite service period of 20 months . "
    "restricted stock units rsus are granted to certain employees and are payable in shares of our common stock . "
    "rsu shares are accounted for at fair value based upon the closing stock price on the date of grant . "
    "the corresponding expense is amortized over the vesting period , typically three years . "
    "the fair values of rsu awards granted during the years ended december 31 , 2018 , 2017 , and 2016 were $ 70.95 , $ 72.47 , and $ 71.46 , respectively . "
    "the number of shares ultimately issued for the rsu program remains constant with the exception of forfeitures . "
    "pursuant to this program , 1.3 million , 1.4 million , and 1.3 million shares were granted and approximately 1.0 million , 0.9 million , and 0.6 million shares were issued during the years ended december 31 , 2018 , 2017 , and 2016 , respectively . "
    "approximately 0.8 million shares are expected to be issued in 2019 . "
    "as of december 31 , 2018 , the total remaining unrecognized compensation cost related to nonvested rsus was $ 112.2 million , which will be amortized over the weighted- average remaining requisite service period of 21 months . "
)

def extract_rsu_fair_values(text: str):
    """Extracts the three RSU fair values for 2018, 2017, 2016 from the scenario text."""
    # regex looks for the sentence that contains "fair values of rsu awards" and then three dollar amounts
    pattern = re.compile(
        r"fair values of rsu awards[^$]*\$\s*([0-9]+\.[0-9]+)\s*,\s*\$\s*([0-9]+\.[0-9]+)\s*,\s*and\s*\$\s*([0-9]+\.[0-9]+)",
        flags=re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find RSU fair value data in the text.")

    # Order in the sentence is 2018, 2017, 2016 (as explicitly stated)
    value_2018 = float(match.group(1))
    value_2017 = float(match.group(2))
    value_2016 = float(match.group(3))
    return {
        2018: value_2018,
        2017: value_2017,
        2016: value_2016,
    }

def compute_percent_change(old_value: float, new_value: float) -> float:
    """Computes the percent change from old_value to new_value (positive means increase)."""
    return (new_value - old_value) / old_value * 100


def main(output_path: str):
    rsu_values = extract_rsu_fair_values(SCENARIO)
    value_2016 = rsu_values[2016]
    value_2017 = rsu_values[2017]

    percent_change = compute_percent_change(value_2016, value_2017)
    # Round to one decimal place as appears in the expected answer (1.4%)
    answer = f"{percent_change:.1f}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percent change in RSU fair values from 2016 to 2017.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
