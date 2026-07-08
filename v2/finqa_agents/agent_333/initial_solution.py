import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Values for future minimum lease commitments for operating leases
    operating_leases_by_period = {
        '2017': 42,
        '2018': 35,
        '2019': 28,
        '2020': 20,
        '2021': 10,
        'thereafter': 28,
    }

    total_minimum_lease_payments = 163  # total as given in the disclosure

    amount_2017 = operating_leases_by_period['2017']

    percent_2017 = amount_2017 / total_minimum_lease_payments * 100

    # round to one decimal place to match presentation in the filing (25.8%)
    answer = f"{percent_2017:.1f}%"

    with open(args.output, 'w') as f_out:
        f_out.write(answer)


if __name__ == '__main__':
    main()
