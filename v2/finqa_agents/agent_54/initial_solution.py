import argparse
import re

def parse_number(value_str):
    """Convert strings like "$ 1380573" or "82767" to int."""
    # remove dollar signs, commas, spaces
    cleaned = re.sub(r'[^0-9.-]', '', value_str)
    if cleaned == '':
        raise ValueError(f"Cannot parse numeric value from: {value_str}")
    return int(cleaned)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to file where the answer will be written')
    args = parser.parse_args()

    # The relevant portion of the table for the year 2005 (Dec 31, 2005)
    # These values were transcribed from the scenario's table.
    table_2005 = {
        'inventories_at_fifo_net': '$ 1294310',
        'adjustments_to_state_inventories_at_lifo': '72789',
        'inventories_at_lifo_net': '$ 1367099'
    }

    # Extract numeric values
    fifo_2005 = parse_number(table_2005['inventories_at_fifo_net'])
    lifo_2005 = parse_number(table_2005['inventories_at_lifo_net'])

    # Compute percentage increase due to LIFO adoption
    increase = lifo_2005 - fifo_2005
    percentage_increase = (increase / fifo_2005) * 100

    # Round to one decimal place to match presentation (5.6%)
    answer = f"{percentage_increase:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()