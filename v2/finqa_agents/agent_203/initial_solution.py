import argparse


def parse_number(value: str) -> float:
    """Convert value like '$ 120.0' or '0.2' or '-' into float (millions)."""
    value = value.strip()
    if value == '-' or value == '' or value.lower() == 'n/a':
        return 0.0
    # remove dollar sign and commas
    value = value.replace('$', '').replace(',', '').strip()
    return float(value)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output answer file')
    args = parser.parse_args()

    # Table excerpt as it appears in the scenario description
    table = [
        # header omitted; we list rows as (row_title, operating_leases, capital_leases)
        ("fiscal 2020", "$ 120.0", "$ 0.2"),
        ("fiscal 2021", "101.7", "0.1"),
        ("fiscal 2022", "85.0", "-"),
        ("fiscal 2023", "63.8", "-"),
        ("fiscal 2024", "49.1", "-"),
        ("after fiscal 2024", "63.0", "-"),
        ("total noncancelable future lease commitments", "$ 482.6", "$ 0.3"),
        ("less : interest", "", "-"),
        ("present value of obligations under capitalleases", "", "$ 0.3"),
    ]

    # Extract needed rows
    commitments_2021_oper = commitments_2021_cap = 0.0
    total_oper = total_cap = 0.0

    for row_title, oper_val, cap_val in table:
        if row_title.strip().lower() == 'fiscal 2021':
            commitments_2021_oper = parse_number(oper_val)
            commitments_2021_cap = parse_number(cap_val)
        elif row_title.strip().lower() == 'total noncancelable future lease commitments':
            total_oper = parse_number(oper_val)
            total_cap = parse_number(cap_val)

    amount_2021 = commitments_2021_oper + commitments_2021_cap
    total_amount = total_oper + total_cap

    if total_amount == 0:
        percent = 0.0
    else:
        percent = (amount_2021 / total_amount) * 100

    # Round to one decimal place as in the provided correct answer
    percent_str = f"{percent:.1f}%"

    with open(args.output, 'w') as f:
        f.write(percent_str)


if __name__ == '__main__':
    main()