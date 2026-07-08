import argparse, re, sys, json, textwrap

def extract_numbers(row_line):
    """Extract all integer/floating numbers (possibly with $ and ,) from a table row string"""
    # Remove dollar signs and commas
    cleaned = re.sub(r'[\$,]', '', row_line)
    # Find all numeric substrings (integers or decimals)
    nums = re.findall(r'\d+(?:\.\d+)?', cleaned)
    return [float(n) for n in nums]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # The scenario table (kept as raw text so that we *reason* over it)
    table_text = textwrap.dedent("""
    |in millions|as of december 2012 fair value of investments|as of december 2012 unfunded commitments|as of december 2012 fair value of investments|unfunded commitments|
    |-|-|-|-|-|
    |private equity funds1|$ 7680|$ 2778|$ 8074|$ 3514|
    |credit funds2|3927|2843|3596|3568|
    |hedge funds3|2167|2014|3165|2014|
    |real estatefunds4|2006|870|1531|1613|
    |total|$ 15780|$ 6491|$ 16366|$ 8695|
    """)

    # Find the line that corresponds to private equity funds (ignore trailing annotation like '1')
    pe_line = None
    for line in table_text.splitlines():
        if line.lower().startswith('|private equity'):
            pe_line = line
            break

    if pe_line is None:
        raise ValueError('Private equity row not found in table.')

    # Extract numeric values from the row
    numbers = extract_numbers(pe_line)
    # According to the table structure, numbers correspond to, in order:
    # 0 -> 2012 fair value, 1 -> 2012 unfunded, 2 -> 2011 fair value, 3 -> 2011 unfunded
    if len(numbers) < 3:
        raise ValueError('Not enough numeric data found in private equity row.')

    fair_value_2012 = numbers[0]
    fair_value_2011 = numbers[2]
    change = abs(fair_value_2012 - fair_value_2011)

    answer = str(int(change))  # The answer should be an integer in millions

    with open(args.output, 'w') as f_out:
        f_out.write(answer)


if __name__ == '__main__':
    main()