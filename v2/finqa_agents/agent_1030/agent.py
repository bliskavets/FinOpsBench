import argparse
import json
from pathlib import Path
from typing import Any, Dict, Optional

"""
Re-worked *agent.py* that fixes the tool-wrapping failure observed in the
previous run.

Main change:
    •  We now create **wrapper functions** that forward to the real helper
       functions defined in *tools_augmented.py* **and** include fully-formed
       Google-style docstrings.  This allows `smolagents.tools.tool()` to
       derive a JSON schema for every argument and therefore register the
       tools without raising `DocstringParsingException`.

The script still supports two execution modes:
    1. OFFLINE (default) – no LLM; we simply call the reference implementation
       to obtain the answer.
    2. LLM – when a real model name and API key are supplied, we instantiate a
       `ToolCallingAgent` from *smolagents* and let the LLM reason with the
       tools.
"""

###############################################################################
# 1.  OFFLINE deterministic path                                              #
###############################################################################

try:
    from correct_plan_augmented import (
        compute_portion_due_within_next_12_months as _offline_answer,
    )
except Exception as exc:  # pragma: no cover – defensive guard
    def _offline_answer() -> str:  # type: ignore
        raise RuntimeError(
            "correct_plan_augmented could not be imported – the agent cannot "
            "run in offline mode."
        ) from exc

###############################################################################
# 2.  LLM / smolagents path (lazy import)                                     #
###############################################################################

def _build_llm_agent(model_name: str, api_key: str, api_base: Optional[str]):
    """Construct and return a `smolagents.ToolCallingAgent` wired to the lease-
    analysis helpers.  Wrapper functions with *complete* docstrings are created
    here so that **smolagents** can generate the required JSON schema without
    errors.
    """

    try:
        # ------------------------------------------------------------------
        # Imports that are only required in LLM mode (kept inside try/except
        # so that OFFLINE mode does not require the packages to be installed).
        # ------------------------------------------------------------------
        from smolagents import ToolCallingAgent  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
        from smolagents.tools import tool as _tool  # type: ignore

        # ------------------------------------------------------------------
        # Import the *real* helper functions (thin logic, DB access, etc.)
        # ------------------------------------------------------------------
        from tools_augmented import (  # pylint: disable=import-error
            list_available_leases as _list_available_leases,
            get_lease_id_by_name as _get_lease_id_by_name,
            list_payment_year_labels_for_lease as _list_payment_year_labels_for_lease,
            get_payment_amount_for_year as _get_payment_amount_for_year,
            get_earliest_numeric_payment_year_for_lease as _get_earliest_numeric_payment_year_for_lease,
            get_total_future_payments_for_lease as _get_total_future_payments_for_lease,
            get_consolidated_total_future_payments as _get_consolidated_total_future_payments,
            get_implicit_rate_for_lease as _get_implicit_rate_for_lease,
        )

        # ------------------------------------------------------------------
        # Define *wrapper* functions with fully-specified docstrings so that
        # `smolagents` can parse them into JSON schemas.
        # ------------------------------------------------------------------
        @_tool
        def list_available_leases() -> list[str]:
            """Return every lease name stored in the database.

            Returns:
                A list of strings – each the *lease_name* value from the
                `leases` table, sorted by `lease_id` ascending.
            """
            return _list_available_leases()

        @_tool
        def get_lease_id_by_name(lease_name: str) -> int:  # noqa: D401
            """Resolve a lease name to its numeric primary key.

            Args:
                lease_name: The exact name of the lease as returned by
                    `list_available_leases()`.

            Returns:
                The integer `lease_id` corresponding to *lease_name*.
            """
            return _get_lease_id_by_name(lease_name)

        @_tool
        def list_payment_year_labels_for_lease(lease_id: int) -> list[str]:
            """Return all *payment_year_label* values for a given lease.

            Args:
                lease_id: Numeric ID obtained from `get_lease_id_by_name()`.

            Returns:
                A list of labels such as "2018", "2019", "years thereafter",
                "total", etc., sorted with numeric years first (ascending).
            """
            return _list_payment_year_labels_for_lease(lease_id)

        @_tool
        def get_payment_amount_for_year(lease_id: int, year_label: str) -> int:
            """Return the amount (in *thousands* of USD) scheduled for a label.

            Args:
                lease_id: Numeric lease identifier.
                year_label: The *payment_year_label* of interest (e.g., "2018",
                    "years thereafter", or "total").

            Returns:
                The amount in **thousands of dollars** for the specified row.
            """
            return _get_payment_amount_for_year(lease_id, year_label)

        @_tool
        def get_earliest_numeric_payment_year_for_lease(lease_id: int) -> int:
            """Return the earliest 4-digit payment year present for a lease.

            Args:
                lease_id: Numeric lease identifier.

            Returns:
                The minimum numeric year (e.g., 2018).
            """
            return _get_earliest_numeric_payment_year_for_lease(lease_id)

        @_tool
        def get_total_future_payments_for_lease(lease_id: int) -> int:
            """Return the *total* future minimum lease payments for a lease.

            Args:
                lease_id: Numeric lease identifier.

            Returns:
                The amount labelled "total" in **thousands of dollars**.
            """
            return _get_total_future_payments_for_lease(lease_id)

        # The next two tools are potentially distracting, but we expose them
        # anyway; they also need proper docstrings.

        @_tool
        def get_consolidated_total_future_payments() -> int:  # noqa: D401
            """Return the grand total of future payments across *all* leases.

            Returns:
                Sum of the "total" rows for every lease (thousands of USD).
            """
            return _get_consolidated_total_future_payments()

        @_tool
        def get_implicit_rate_for_lease(lease_id: int) -> float:  # noqa: D401
            """Return the implicit annual percentage rate (% APR) for a lease.

            Args:
                lease_id: Numeric lease identifier.

            Returns:
                The floating-point implicit rate (e.g., 5.13).
            """
            return _get_implicit_rate_for_lease(lease_id)

        # ------------------------------------------------------------------
        # Assemble the agent
        # ------------------------------------------------------------------
        tool_objs = [
            list_available_leases,
            get_lease_id_by_name,
            list_payment_year_labels_for_lease,
            get_payment_amount_for_year,
            get_earliest_numeric_payment_year_for_lease,
            get_total_future_payments_for_lease,
            get_consolidated_total_future_payments,
            get_implicit_rate_for_lease,
        ]

        chat_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        agent = ToolCallingAgent(
            tools=tool_objs,
            model=chat_model,
            max_steps=12,
            verbosity_level=0,
            return_full_result=True,
        )
        return agent

    except ImportError as exc:  # pragma: no cover – smolagents not installed
        raise ImportError(
            "smolagents package is required for LLM mode but is not installed."
        ) from exc

###############################################################################
# 3.  CLI entry-point                                                         #
###############################################################################

def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))


def main() -> None:  # noqa: D401
    """Run the agent in either OFFLINE or LLM mode."""

    parser = argparse.ArgumentParser(description="Lease-analysis agent runner.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="offline")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    out_file = Path(args.output)
    verbose_file = Path(args.output_verbose)

    # ------------------------------------------------------------------
    # OFFLINE path (no real LLM interaction)
    # ------------------------------------------------------------------
    if args.model_name.lower() == "offline" or not args.api_key:
        answer = _offline_answer().strip()
        out_file.write_text(answer)
        _write_json(
            verbose_file,
            {
                "mode": "offline",
                "answer": answer,
                "reasoning": "Computed deterministically via correct_plan_augmented logic.",
            },
        )
        return

    # ------------------------------------------------------------------
    # LLM path via smolagents
    # ------------------------------------------------------------------
    agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    result = agent.run(system_prompt)  # smolagents.AgentResult

    out_file.write_text(result.output.strip())
    verbose_payload: Dict[str, Any] = {
        "mode": "llm",
        "output": result.output,
        "messages": [
            m.as_dict() if hasattr(m, "as_dict") else str(m) for m in result.messages
        ],
    }
    _write_json(verbose_file, verbose_payload)


if __name__ == "__main__":
    main()  # pragma: no cover
