import argparse, re, json, sys, os

def extract_numeric(val: str):
    """Convert a string like "$ 47292" or "2.36%" to float (just the number part)."""
    # remove dollar sign, commas, parentheses, percentage sign
    cleaned = val.replace('$', '').replace(',', '').strip()
    # keep negative sign if any
    cleaned = re.sub(r'[()%]', '', cleaned)
    try:
        return float(cleaned)
    except ValueError:
        # return None if cannot convert
        return None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Table as given in the prompt
    table = {
        'net interest income 2013 managed basis ( a ) ( b )': {
            '2017': '$ 51410',
            '2016': '$ 47292',
            '2015': '$ 44620'
        },
        'less : cib markets net interest income ( c )': {
            '2017': '4630',
            '2016': '6334',
            '2015': '5298'
        }
    }

    total_net_interest_2016 = extract_numeric(table['net interest income 2013 managed basis ( a ) ( b )']['2016'])
    cib_net_interest_2016 = extract_numeric(table['less : cib markets net interest income ( c )']['2016'])

    if total_net_interest_2016 == 0:
        raise ValueError("Total net interest income for 2016 is zero, cannot compute percentage.")

    percentage = (cib_net_interest_2016 / total_net_interest_2016) * 100

    # round to one decimal as in the expected answer
    answer = f"{percentage:.1f}%"

    # write to output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()