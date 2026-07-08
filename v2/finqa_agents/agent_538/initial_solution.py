import argparse
import json

def main():
    parser = argparse.ArgumentParser(description="Compute percent decline in HUM stock performance 2011-2012")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Table values extracted from the scenario
    hum_performance = {
        "12/31/2010": 100,
        "12/31/2011": 162,
        "12/31/2012": 128,
        "12/31/2013": 195,
        "12/31/2014": 274,
        "12/31/2015": 343,
    }

    value_2011 = hum_performance["12/31/2011"]
    value_2012 = hum_performance["12/31/2012"]

    decline = (value_2012 - value_2011) / value_2011 * 100  # negative number
    # Round to nearest whole percent as shown in correct answer
    decline_rounded = round(decline)
    answer = f"{decline_rounded}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()