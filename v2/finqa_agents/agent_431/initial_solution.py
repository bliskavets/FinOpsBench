import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer.')
    args = parser.parse_args()

    # Operating lease obligations extracted from the disclosure table (in millions)
    operating_lease_obligations = {
        '2010': 165,
        '2011': 140,
        '2012': 121,
        '2013': 102,
        '2014': 84,
        'later_years': 313,
        'total': 909
    }

    # "Currently due" is interpreted as the amount due in the current year (2010 in the table)
    current_due = operating_lease_obligations['2010']
    total_due = operating_lease_obligations['total']

    percentage = (current_due / total_due) * 100
    # Round to the nearest whole percent as typically presented in financial summaries
    percentage_rounded = round(percentage)

    answer = f"{percentage_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()