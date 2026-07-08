import argparse

"""
Initial solution for computing the percentage increase in the operating lease
obligations from 2009 to 2010.

The relevant data are located in the row labeled "operating lease obligations"
from the table contained in the scenario description.  According to the table
these figures (expressed in millions of dollars) are:

    2009 : 1,328
    2010 : 1,470

The percentage increase is therefore

      1,470 - 1,328
    -------------------  * 100  =  10.6326 %  →  10.6 % (one-decimal rounding)
          1,328

The script below carries out that calculation programmatically and writes the
result to the file supplied through the ``--output`` CLI argument.
"""

def main(output_path: str) -> None:
    # Values for operating lease obligations taken from the table (in millions of dollars)
    operating_lease_obligations = {
        2009: 1328,
        2010: 1470,
    }

    # Compute the percentage increase from 2009 to 2010
    start_value = operating_lease_obligations[2009]
    end_value = operating_lease_obligations[2010]

    percentage_increase = (end_value - start_value) / start_value * 100

    # Round to one decimal place as presented in the expected answer
    answer = f"{percentage_increase:.1f}%"

    # Write the answer to the specified output file
    with open(output_path, "w", encoding="utf-8") as fout:
        fout.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required percentage increase and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    main(args.output)
