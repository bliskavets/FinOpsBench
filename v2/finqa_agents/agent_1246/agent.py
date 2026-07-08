import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    fetch_debt_components,
    totalize_debt,
    compute_percentage_change,
    list_instruments,
    average_coupon_for_company,
)

# ---------------------------------------------------------------------------
# smolagents – obtain the `tool` decorator if the lib is available. If the
# library is NOT installed (e.g. during certain CI phases) we silently fall
# back to a no-op decorator so that the file continues to import & run.
# ---------------------------------------------------------------------------

def _maybe_get_tool_decorator():  # type: () -> Any
    try:
        from smolagents.tools import tool  # type: ignore

        return tool
    except Exception:  # pragma: no cover – "smolagents" not available

        def _noop(func):  # type: ignore
            return func

        return _noop


_tool = _maybe_get_tool_decorator()

# ---------------------------------------------------------------------------
# PUBLIC TOOL WRAPPERS (exposed to the language-model agent)                  
# Each wrapper **must** have a fully-specified Google-style docstring so that
# smolagents can autogenerate a JSON schema without throwing exceptions.
# ---------------------------------------------------------------------------


@_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for *company_name*.

    Args:
        company_name: Full legal company name (case-insensitive), e.g. "Aon plc".

    Returns:
        The integer ``company_id`` used internally in the database.  Raises
        ``ValueError`` (surfaced as a tool error) if no such company exists or
        if the name is ambiguous.
    """

    return get_company_id(company_name)


@_tool
def get_total_debt_tool(company_id: int, fiscal_year: int) -> float:  # noqa: D401,E501
    """Return *total debt* (in millions USD) for a given company & year.

    Internally, the function fetches individual debt components (short-term,
    long-term, etc.) from the database and sums them so the agent receives a
    single consolidated figure.

    Args:
        company_id: Numeric identifier that can be obtained via
            ``get_company_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. ``2015``).

    Returns:
        Total debt expressed in **millions** of USD as a ``float``.
    """

    comps = fetch_debt_components(company_id, fiscal_year)
    return totalize_debt(comps)


@_tool
def compute_percentage_change_tool(current_value: float, previous_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage change between two numeric values.

    Args:
        current_value: The newer / current period value.
        previous_value: The comparison-period value.

    Returns:
        Percentage change computed as ``(current_value − previous_value) /
        previous_value * 100``.  The raw (un-rounded) ``float`` is returned so
        the agent may decide its own rounding policy.
    """

    return compute_percentage_change(current_value, previous_value)


# ---------------------------------------------------------------------------
# Distraction / non-essential tools – exposed but *not* required to answer   
# the main question.                                                         
# ---------------------------------------------------------------------------


@_tool
def list_instruments_tool(company_id: int, fiscal_year: int) -> List[Dict[str, Any]]:  # noqa: D401,E501
    """Return information about debt instruments for *company_id* & *fiscal_year*.

    This helper is a red herring with respect to the percentage-change task
    but may be useful for expanded analyses.

    Args:
        company_id: Numeric company identifier.
        fiscal_year: Four-digit fiscal year.

    Returns:
        A list of dictionaries, each containing ``name``, ``coupon_pct``,
        ``maturity_year`` and ``amount_mil`` keys.
    """

    return list_instruments(company_id, fiscal_year)


@_tool
def average_coupon_for_company_tool(company_id: int) -> float:  # noqa: D401
    """Return the average coupon rate across all recorded instruments.

    Args:
        company_id: Numeric identifier for the target company.

    Returns:
        The arithmetic mean coupon rate (percentage) across the company's
        instruments.
    """

    return average_coupon_for_company(company_id)


# ---------------------------------------------------------------------------
# OFFLINE HELPER – when a *real* LLM is not requested we compute the answer  
# deterministically via direct function calls, ensuring reproducibility.     
# ---------------------------------------------------------------------------

def _compute_answer_offline() -> str:
    aon_id = get_company_id("Aon plc")
    total_2014 = totalize_debt(fetch_debt_components(aon_id, 2014))
    total_2015 = totalize_debt(fetch_debt_components(aon_id, 2015))
    pct = compute_percentage_change(total_2015, total_2014)
    return f"{round(pct, 1)}%"


# ---------------------------------------------------------------------------
# Build an LLM-powered ToolCallingAgent only when a *real* model is desired.
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # noqa: D401,E501
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    toolset = [
        get_company_id_tool,
        get_total_debt_tool,
        compute_percentage_change_tool,
        list_instruments_tool,  # noise
        average_coupon_for_company_tool,  # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# MAIN – command-line interface                                              
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the Aon-debt QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="stub")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Decide execution path – deterministic vs. LLM-driven               
    # ------------------------------------------------------------------
    if args.model_name.lower() in {"stub", "offline", "dummy"}:
        final_answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "stub",
            "reasoning": "Computed deterministically via direct tool calls.",
            "answer": final_answer,
        }
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = str(agent_result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": [str(m) for m in agent_result.messages],
        }

    # ------------------------------------------------------------------
    # Persist outputs                                                    
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()