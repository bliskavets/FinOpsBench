import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Values extracted from the provided scenario table (in mmboe)
    extensions_discoveries_total = 161  # "extensions and discoveries" – total column
    pud_2013_total = 701               # proved undeveloped reserves as of Dec 31, 2013 – total column
    pud_2014_total = 689               # proved undeveloped reserves as of Dec 31, 2014 – total column

    # Compute the required percentage
    numerator = extensions_discoveries_total + pud_2013_total
    percentage = (numerator / pud_2014_total) * 100

    # Format to one decimal place followed by a percent sign
    answer = f"{percentage:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()