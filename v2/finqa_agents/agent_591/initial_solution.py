import argparse
import re


def parse_table(table_str):
    """Parse markdown table and return list of (project, gross_mw) tuples"""
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]
    # skip header separator lines (---) etc.
    data_lines = []
    for ln in lines:
        if ln.startswith('|') and not set(ln.strip('|').strip()).issubset({'-', ' '}):
            data_lines.append(ln)
    # first data line after header will be index 2 (header, separator), but we already filtered separator
    # So first line is header, skip it
    data_lines = data_lines[1:]  # skip header row
    projects = []
    for ln in data_lines:
        parts = [p.strip() for p in ln.strip('|').split('|')]
        if len(parts) < 4:
            continue
        project_name = parts[0].lower()
        try:
            gross_mw = int(re.sub(r'[^0-9]', '', parts[3]))
        except ValueError:
            continue
        projects.append((project_name, gross_mw))
    return projects


def compute_percentage(projects, target_project):
    total_mw = sum(mw for _, mw in projects)
    target_mw = sum(mw for name, mw in projects if target_project in name)
    if total_mw == 0:
        return 0.0
    return round(target_mw / total_mw * 100)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The table extracted from the scenario description
    table_str = """
    |project|location|fuel|gross mw|aes equity interest ( percent rounded )|
    |-|-|-|-|-|
    |ballylumford|united kingdom|gas|1246|100% ( 100 % )|
    |jhrh ( 1 )|china|hydro|379|35% ( 35 % )|
    |nueva ventanas|chile|coal|272|71% ( 71 % )|
    |st . nikola|bulgaria|wind|156|89% ( 89 % )|
    |guacolda 4 ( 2 )|chile|coal|152|35% ( 35 % )|
    |dong qi ( 3 )|china|wind|49|49% ( 49 % )|
    |huanghua ii ( 3 )|china|wind|49|49% ( 49 % )|
    |st . patrick|france|wind|35|100% ( 100 % )|
    |north rhins|scotland|wind|22|100% ( 100 % )|
    |kepezkaya|turkey|hydro|28|51% ( 51 % )|
    |damlapinar ( 4 )|turkey|hydro|16|51% ( 51 % )|
    """

    projects = parse_table(table_str)
    percentage = compute_percentage(projects, 'ballylumford')

    with open(args.output, 'w') as f:
        f.write(f"{percentage}%")


if __name__ == '__main__':
    main()
