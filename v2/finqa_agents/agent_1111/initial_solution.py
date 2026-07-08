import argparse
import re

def parse_revenue(table_str):
    lines = [line.strip() for line in table_str.strip().split('\n') if line.strip()]
    # locate header to know indices but we assume columns order 2014, 2013, 2012
    for line in lines:
        # remove leading and trailing | and split by |
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if cells and cells[0].lower().startswith('revenue'):
            # extract numbers from the 2014 and 2013 cells
            rev_2014 = float(re.sub(r'[^0-9.]+', '', cells[1]))
            rev_2013 = float(re.sub(r'[^0-9.]+', '', cells[2]))
            return rev_2014, rev_2013
    raise ValueError('Revenue row not found')

def compute_growth(rev_new, rev_old):
    return (rev_new - rev_old) / rev_old * 100.0

def main(output_path):
    table = """
    |years ended december 31 ( millions except percentage data )|2014|2013|2012|
    |-|-|-|-|
    |revenue|$ 7834|$ 7789|$ 7632|
    |operating income|1648|1540|1493|
    |operating margin|21.0% ( 21.0 % )|19.8% ( 19.8 % )|19.6% ( 19.6 % )|
    """
    rev2014, rev2013 = parse_revenue(table)
    growth = compute_growth(rev2014, rev2013)
    answer = f"{growth:.1f}%"
    # write answer
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
