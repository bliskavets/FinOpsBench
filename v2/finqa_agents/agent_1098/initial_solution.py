import argparse
import re

def parse_values(text):
    acquired_technology = None
    total_consideration = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('|') and line.endswith('|'):
            # remove starting and ending '|', then split
            parts = [p.strip() for p in line[1:-1].split('|')]
            if len(parts) != 2:
                continue
            key, value = parts
            # normalise key
            key_lower = key.lower()
            # clean value
            value_clean = re.sub(r'[^0-9.]+', '', value)
            try:
                num = float(value_clean)
            except ValueError:
                continue
            if 'acquired technology' in key_lower:
                acquired_technology = num
            elif 'total consideration' in key_lower:
                total_consideration = num
    return acquired_technology, total_consideration


def compute_percentage(acquired_tech, total):
    if acquired_tech is None or total is None or total == 0:
        raise ValueError('Required values not found in the scenario text')
    return round(acquired_tech / total * 100, 1)


def main():
    scenario_text = """
notes to consolidated financial statements ( continued ) note 4 2014acquisitions ( continued ) acquisition of emagic gmbh during the fourth quarter of 2002 , the company acquired emagic gmbh ( emagic ) , a provider of professional software solutions for computer based music production , for approximately $ 30 million in cash ; $ 26 million of which was paid immediately upon closing of the deal and $ 4 million of which was held-back for future payment contingent on continued employment by certain employees that would be allocated to future compensation expense in the appropriate periods over the following 3 years .
....
----
Table:

|net tangible assets acquired|$ 2.3|
|-|-|
|acquired technology|3.8|
|tradename|0.8|
|in-process research and development|0.5|
|goodwill|18.6|
|total consideration|$ 26.0|
----
"""
    acquired_tech, total_consideration = parse_values(scenario_text)
    percentage = compute_percentage(acquired_tech, total_consideration)
    answer = f"{percentage}%"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = main()
    with open(args.output, 'w') as f:
        f.write(result)
