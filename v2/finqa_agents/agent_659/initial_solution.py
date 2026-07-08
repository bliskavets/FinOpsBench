import argparse
import re


def extract_values(table_str, entity_name):
    """Extract numeric values for the given entity across columns from the table string."""
    pattern = rf"\|\s*{re.escape(entity_name)}\s*\|([^\n]+)"
    m = re.search(pattern, table_str, flags=re.IGNORECASE)
    if not m:
        raise ValueError(f"Entity '{entity_name}' not found in table.")
    # Split captured group by '|', strip $, commas and spaces
    raw_values = m.group(1).split('|')
    cleaned = []
    for val in raw_values:
        val = val.strip()
        # take everything that looks like a number (remove $ and commas)
        num_match = re.search(r"([\d,.]+)", val)
        if num_match:
            num_str = num_match.group(1).replace(',', '')
            cleaned.append(float(num_str))
    return cleaned


def compute_cumulative_return(initial, final):
    """Return cumulative percentage change from initial to final rounded to nearest integer."""
    if initial == 0:
        raise ValueError("Initial value cannot be zero for return computation")
    return_pct = (final - initial) / initial * 100
    # Round to nearest integer keeping sign
    return int(round(return_pct))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The raw table excerpt from the scenario description
    table = """
    |lkq corporation|$ 100|$ 55|$ 93|$ 108|$ 143|$ 201|
    |nasdaq stock market ( u.s. ) index|$ 100|$ 59|$ 86|$ 100|$ 98|$ 114|
    |peer group|$ 100|$ 83|$ 100|$ 139|$ 187|$ 210|
    """

    # Extract series for LKQ and peer group
    lkq_values = extract_values(table, 'lkq corporation')
    peer_values = extract_values(table, 'peer group')

    # Positions: first value is 12/31/2007, last value is 12/31/2012
    lkq_return = compute_cumulative_return(lkq_values[0], lkq_values[-1])
    peer_return = compute_cumulative_return(peer_values[0], peer_values[-1])

    difference = lkq_return - peer_return  # Could be negative
    answer = f"{difference:+d}%"  # include sign

    # The desired answer format from the example is "-9%" (without + for positive),
    # So remove the plus sign if positive.
    if answer.startswith('+'):
        answer = answer[1:]

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
