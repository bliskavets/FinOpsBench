import argparse
import re


def clean_numeric(value: str) -> float:
    """Convert the textual numeric representation found in the disclosure to a
    float.  Removes '$', commas, spaces and converts to float."""
    return float(re.sub(r"[^0-9.]+", "", value))


def calculate_percentage():
    """Hard-codes the table values from the 10-K excerpt, then computes the
    requested percentage (federal NOLs expiring 2009-2013 as a share of the
    total federal NOL carry-forwards). Returns that percentage formatted to
    two decimals followed by a percent sign.
    """
    # Table extracted from the narrative (values are in thousands)
    # The strings preserve the exact formatting seen in the excerpt so that
    # the cleaning logic resembles what an agent would need to do.
    nol_table = {
        "2004 to 2008": {"federal": "$ 1451", "state": "$ 483578"},
        "2009 to 2013": {"federal": "12234", "state": "66666"},
        "2014 to 2018": {"federal": "10191", "state": "235589"},
        "2019 to 2023": {"federal": "903010", "state": "728139"},
        "total": {"federal": "$ 926886", "state": "$ 1513972"},
    }

    federal_total = clean_numeric(nol_table["total"]["federal"])
    federal_2009_2013 = clean_numeric(nol_table["2009 to 2013"]["federal"])

    percentage = (federal_2009_2013 / federal_total) * 100.0
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = calculate_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
