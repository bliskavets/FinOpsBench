import argparse
import re


def parse_value(text: str) -> int:
    """Convert a string like '$ 23,988' or '23988' to int 23988."""
    cleaned = re.sub(r"[\$, ]", "", text)  # strip $, commas and spaces
    return int(cleaned)


def extract_operating_revenues(table_str: str):
    """Return the 2014 and 2013 total operating revenues as integers."""
    target = "total operatingrevenues"  # what we are looking for (lower-case)

    for raw_line in table_str.strip().split("\n"):
        line = raw_line.lower()
        if target in line:
            # Example line →  "|total operatingrevenues|$ 23988|$ 21963|$ 20926|"
            parts = [p.strip() for p in line.split("|") if p.strip()]
            # expected → ["total operatingrevenues", "$ 23988", "$ 21963", "$ 20926"]
            if len(parts) < 4:
                raise ValueError("Unexpected table format for total operating revenues row")
            val_2014 = parse_value(parts[1])
            val_2013 = parse_value(parts[2])
            return val_2014, val_2013

    raise ValueError("Could not find total operating revenues row in the table")


def compute_rate_of_increase_2014_over_2013(val_2014: int, val_2013: int) -> str:
    """Return the rate of increase (2014 over 2013) expressed as a whole-number percent."""
    rate_percentage = (val_2014 / val_2013) * 100  # percentage relative to 2013
    return f"{int(round(rate_percentage))}%"  # round to nearest whole percent


def main():
    table_str = """
|millions|2014|2013|2012|
|-|-|-|-|
|agricultural products|$ 3777|$ 3276|$ 3280|
|automotive|2103|2077|1807|
|chemicals|3664|3501|3238|
|coal|4127|3978|3912|
|industrial products|4400|3822|3494|
|intermodal|4489|4030|3955|
|total freight revenues|$ 22560|$ 20684|$ 19686|
|other revenues|1428|1279|1240|
|total operatingrevenues|$ 23988|$ 21963|$ 20926|
"""

    val_2014, val_2013 = extract_operating_revenues(table_str)
    return compute_rate_of_increase_2014_over_2013(val_2014, val_2013)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2014 rate of increase in total operating revenues")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w") as f:
        f.write(answer)
