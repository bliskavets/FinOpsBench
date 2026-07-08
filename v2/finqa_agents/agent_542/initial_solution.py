import argparse
import re

TABLE = """
|quest|fta|66|
|dsport|fta|43|
|nordic broadcast networks ( a )|broadcast|34|
|quest red|fta|27|
|giallo|fta|25|
|frisbee|fta|25|
|focus|fta|25|
|k2|fta|25|
|nove|fta|25|
|discovery hd world|pay|17|
|dkiss|pay|15|
|shed|pay|12|
|discovery hd theater|pay|11|
|discovery history|pay|10|
|discovery civilization|pay|8|
|discovery world|pay|6|
|discovery en espanol ( u.s. )|pay|6|
|discovery familia ( u.s. )|pay|6|
|discovery historia|pay|6|
"""

def parse_table(table_str):
    # Each data line is between pipes, we capture service, distribution type, number
    rows = []
    for line in table_str.strip().splitlines():
        line = line.strip()
        if not line or not line.startswith('|'):
            continue
        # remove leading and trailing pipe then split
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) != 3:
            continue  # skip header or malformed
        service, dist_type, number_str = parts
        # keep only digits for number
        match = re.search(r"[0-9]+", number_str)
        number = int(match.group()) if match else None
        rows.append((service.lower(), dist_type.lower(), number))
    return rows

def compute_combined_subscribers(rows, services):
    total = 0
    missing = []
    for target in services:
        found = False
        for service, dist_type, num in rows:
            if service == target.lower():
                total += num
                found = True
                break
        if not found:
            missing.append(target)
    if missing:
        raise ValueError(f"Services not found in table: {missing}")
    return total

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    rows = parse_table(TABLE)
    target_services = ["discovery hd world", "dkiss"]
    total = compute_combined_subscribers(rows, target_services)

    with open(args.output, 'w') as f:
        f.write(str(total))

if __name__ == '__main__':
    main()
