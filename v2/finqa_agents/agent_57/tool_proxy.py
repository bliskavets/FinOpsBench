from __future__ import annotations

"""tool_proxy.py – expose business-logic helpers from *tools_augmented.py* as
smolagents-compatible tools.

agent_runner.py expects a module-level variable ``TOOLS`` holding a list of
callables that were decorated with ``@smolagents.tools.tool`` so that the
library can auto-generate the JSON schema required for tool calling.

Each wrapper function therefore *must* contain a docstring that lists and
explains **every** parameter; otherwise *smolagents* raises a
``DocstringParsingException``.  The previous revision lacked such argument
sections for several functions, which is fixed below.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_payment_buckets,
    get_operating_lease_amount,
    get_total_operating_lease_amount,
    get_capital_lease_amount,
    list_subsidiaries,
    get_claims_liability_range,
)

###############################################################################
#                         Wrapper definitions (decorated)                    #
###############################################################################


@_make_tool
def list_payment_buckets_tool(reporting_year: int, short_term_only: bool = False) -> List[str]:
    """Return the payment-bucket labels for operating leases.

    Args:
        reporting_year: Fiscal year of the disclosure (e.g., ``2016``).
        short_term_only: When *True* restricts the output to buckets that are
            flagged as short-term (≤ 12 months).

    Returns:
        A list of bucket labels such as ``["2017", "2018", "Later Years"]``.
    """

    return list_payment_buckets(reporting_year, short_term_only)


@_make_tool
def get_operating_lease_amount_tool(reporting_year: int, bucket_label: str) -> float:
    """Return the operating-lease amount for a specific payment bucket.

    Args:
        reporting_year: Fiscal year of the disclosure we are querying
            (e.g., ``2016``).
        bucket_label: Bucket label previously obtained via
            :pyfunc:`list_payment_buckets_tool`, e.g. ``"2017"`` or
            ``"Total"``.

    Returns:
        The obligation amount in *millions* of USD that falls within the
        specified bucket.
    """

    return get_operating_lease_amount(reporting_year, bucket_label)


@_make_tool
def get_total_operating_lease_amount_tool(reporting_year: int) -> float:
    """Return the *total* future minimum operating-lease payments.

    Args:
        reporting_year: Fiscal year of the disclosure (e.g., ``2016``).

    Returns:
        Total future minimum operating-lease payments for the given year,
        expressed in millions of USD.
    """

    return get_total_operating_lease_amount(reporting_year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – included for completeness              #
# ---------------------------------------------------------------------------


@_make_tool
def get_capital_lease_amount_tool(reporting_year: int, bucket_label: str) -> float:
    """Return the capital-lease obligation for a payment bucket.

    Args:
        reporting_year: Fiscal year of interest (e.g., ``2016``).
        bucket_label: Payment-bucket label such as ``"2020"`` or ``"Total"``.

    Returns:
        The capital-lease amount (in millions USD) scheduled for the bucket.
    """

    return get_capital_lease_amount(reporting_year, bucket_label)


@_make_tool
def list_subsidiaries_tool() -> List[str]:
    """Return the company’s subsidiary names.

    Args:
        None

    Returns:
        A list of subsidiary names.  (Noise – not required to solve the main
        question.)
    """

    return list_subsidiaries()


@_make_tool
def get_claims_liability_range_tool(subsidiary_name: str) -> Tuple[float, float]:
    """Return the estimated liability range for a subsidiary.

    Args:
        subsidiary_name: Exact name of the subsidiary as returned by
            :pyfunc:`list_subsidiaries_tool`.

    Returns:
        A tuple ``(low_estimate, high_estimate)``, each value being a float in
        millions of USD.
    """

    return get_claims_liability_range(subsidiary_name)

###############################################################################
#                        Export list consumed by agent_runner                #
###############################################################################

TOOLS = [
    list_payment_buckets_tool,
    get_operating_lease_amount_tool,
    get_total_operating_lease_amount_tool,
    get_capital_lease_amount_tool,
    list_subsidiaries_tool,
    get_claims_liability_range_tool,
]