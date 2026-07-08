import argparse
import re

TABLE = """
|balance january 1 2008|1334|-138 ( 138 )|1196|
|shares sold to optionees less shares exchanged|2013|5|5|
|shares issued under employee stock purchase plan|2013|2|2|
|stock repurchase program|2013|-21 ( 21 )|-21 ( 21 )|
|issued on conversions of debentures|2013|12|12|
|balance december 31 2008|1334|-140 ( 140 )|1194|
|shares sold to optionees less shares exchanged|2013|4|4|
|vesting of restricted stock|2013|1|1|
|shares issued under employee stock purchase plan|2013|4|4|
|stock repurchase program|2013|-8 ( 8 )|-8 ( 8 )|
|balance december 31 2009|1334|-139 ( 139 )|1195|
|acquisition of smith international inc .|100|76|176|
|shares sold to optionees less shares exchanged|2013|6|6|
|shares issued under employee stock purchase plan|2013|3|3|
|stock repurchase program|2013|-27 ( 27 )|-27 ( 27 )|
|issued on conversions of debentures|2013|8|8|
|balance december 31 2010|1434|-73 ( 73 )|1361|
"""


def extract_balance(year: int) -> float:
    """Extract the shares outstanding balance for December 31 of a given year."""
    pattern = re.compile(rf"^\|balance december 31 {year}\|([^|]*)\|([^|]*)\|([^|]*)\|", re.IGNORECASE)
    for line in TABLE.strip().splitlines():
        line = line.strip()
        match = pattern.match(line)
        if match:
            # The shares outstanding amount is the 3rd captured group (index 3) because first is entire, then 3 groups
            value_str = match.group(3).strip()
            # Remove any characters that are not digits or decimal point or minus sign
            clean = re.sub(r"[^0-9.\-]", "", value_str)
            return float(clean)
    raise ValueError(f"Balance for year {year} not found")


def compute_average(begin_year_end_balance: float, end_year_balance: float) -> float:
    return (begin_year_end_balance + end_year_balance) / 2.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    begin_balance = extract_balance(2008)  # End of 2008 is beginning of 2009
    end_balance = extract_balance(2009)    # End of 2009
    average_balance = compute_average(begin_balance, end_balance)

    # Ensure we keep one decimal as in sample answer (1194.5)
    answer = f"{average_balance:.1f}"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()