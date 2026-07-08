import argparse
import json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the result will be stored")
    args = parser.parse_args()

    # Re-create the relevant part of the table contained in the scenario description.
    # The scenario states that all series start at $100 on September 27, 2013 and then
    # provides the dollar values for each subsequent September through 2018.
    # We only need the September 2014 values to answer the question.

    # The table reproduced as a nested mapping: { series_name : { year : value } }
    data = {
        "apple inc .": {
            2013: 100,
            2014: 149,
            2015: 173,
            2016: 174,
            2017: 242,
            2018: 359,
        },
        "s&p 500 index": {
            2013: 100,
            2014: 120,
            2015: 119,
            2016: 137,
            2017: 163,
            2018: 192,
        },
        "s&p information technology index": {
            2013: 100,
            2014: 129,
            2015: 132,
            2016: 162,
            2017: 209,
            2018: 275,
        },
        "dow jones u.s . technology supersector index": {
            2013: 100,
            2014: 130,
            2015: 130,
            2016: 159,
            2017: 203,
            2018: 266,
        },
    }

    # Extract the September 2014 returns
    apple_2014 = data["apple inc ."][2014]
    it_index_2014 = data["s&p information technology index"][2014]

    # Determine whether Apple out-performed the S&P Information Technology Index
    answer = "yes" if apple_2014 > it_index_2014 else "no"

    # Write the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
