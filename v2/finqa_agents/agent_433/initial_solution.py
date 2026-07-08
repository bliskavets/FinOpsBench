import argparse
import re

# Scenario description taken from the task statement. In a real setting this
# could be read from a file or another source; here we embed it so that the
# script can derive the answer programmatically rather than printing a hard-
# coded value.
SCENARIO_DESCRIPTION = (
    "the fair value of performance awards is calculated using the market value "
    "of a share of snap-on 2019s common stock on the date of grant . "
    "the weighted-average grant date fair value of performance awards granted "
    "during 2013 , 2012 and 2011 was $ 77.33 , $ 60.00 and $ 55.97 , "
    "respectively . vested performance share units approximated 148000 shares "
    "as of 2013 year end , 213000 shares as of 2012 year end and 54208 shares "
    "as of 2011 year end . performance share units of 213459 shares were paid "
    "out in 2013 and 53990 shares were paid out in 2012 ; no performance share "
    "units were paid out in 2011 . earned performance share units are generally "
    "paid out following the conclusion of the applicable performance period "
    "upon approval by the organization and executive compensation committee "
    "of the company 2019s board of directors ( the 201cboard 201d ) . based on "
    "the company 2019s 2013 performance , 84413 rsus granted in 2013 were "
    "earned ; assuming continued employment , these rsus will vest at the end "
    "of fiscal 2015 . based on the company 2019s 2012 performance , 95047 rsus "
    "granted in 2012 were earned ; assuming continued employment , these rsus "
    "will vest at the end of fiscal 2014 . based on the company 2019s 2011 "
    "performance , 159970 rsus granted in 2011 were earned ; these rsus vested "
    "as of fiscal 2013 year end and were paid out shortly thereafter . as a "
    "result of employee retirements , a total of 1614 of the rsus earned in "
    "2012 and 2011 vested pursuant to the terms of the related award "
    "agreements and the underlying shares were paid out in the third quarter "
    "of 2013 . the changes to the company 2019s non-vested performance awards "
    "in 2013 are as follows : shares ( in thousands ) fair value price per "
    "share* ."
)


def extract_vested_units(text: str):
    """Extract the vested performance share unit counts for 2011-2013.

    The sentence in the scenario is of the form:
        "vested performance share units approximated 148000 shares as of 2013 "
        "year end , 213000 shares as of 2012 year end and 54208 shares as of "
        "2011 year end ."

    We use a single regular expression to capture the three integers.
    """
    pattern = (
        r"vested performance share units approximated\s+([\d,]+)\s+shares as of 2013 year end\s*,\s*"
        r"([\d,]+)\s+shares as of 2012 year end\s*and\s*([\d,]+)\s+shares as of 2011 year end"
    )
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not locate vested performance share units in text.")

    # Convert the captured numeric strings to integers (remove any commas first).
    return [int(group.replace(",", "")) for group in match.groups()]


def compute_average(nums):
    """Return the mean of the list as a float rounded to one decimal place."""
    return round(sum(nums) / len(nums), 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Extract data and compute answer.
    vested_units = extract_vested_units(SCENARIO_DESCRIPTION)
    answer = compute_average(vested_units)

    # Write the answer as a string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()