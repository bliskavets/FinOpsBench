import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation environment is expected to provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the *augmented* tool-layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id as _find_company_id,
    get_balance_sheet_statement_id as _get_balance_sheet_statement_id,
    get_statement_metric_value as _get_statement_metric_value,
    calculate_equity as _calculate_equity,
    list_available_metrics as _list_available_metrics,
    get_reported_value as _get_reported_value,
)

###############################################################################
# Wrapper functions exposed to the LLM (decorated via `smolagents.tools.tool`)
###############################################################################

# NOTE → smolagents insists on *Google-style* docstrings that explicitly
# describe every argument and the return value.  Make sure each decorated
# function complies, otherwise JSON-schema generation will fail.


@_tool
def find_company_id(company_name: str) -> int:
    """Return the internal identifier of *company_name* (case-insensitive).

    Args:
        company_name: The full legal name of the corporation, e.g. "JPMorgan Chase & Co.".

    Returns:
        The integer ``company_id`` that uniquely identifies the company inside the
        synthetic finance database.
    """
    return _find_company_id(company_name)


@_tool
def get_balance_sheet_statement_id(company_id: int, year: int) -> int:
    """Retrieve the balance-sheet *statement_id* for the given company and year.

    Args:
        company_id: Identifier previously obtained via ``find_company_id``.
        year: Fiscal year of interest (e.g. ``2007``).

    Returns:
        The integer ``statement_id`` corresponding to the company’s balance-sheet
        for the specified year.
    """
    return _get_balance_sheet_statement_id(company_id, year)


@_tool
def get_statement_metric_value(statement_id: int, metric: str, basis: str = "pro_forma") -> float:
    """Fetch the numeric value (in billions USD) of a metric for a statement.

    Args:
        statement_id: Identifier of the balance-sheet statement as returned by
            ``get_balance_sheet_statement_id``.
        metric: Canonical metric name (e.g. ``"assets"``) **or** any alias stored in
            the database (e.g. ``"total assets"``).
        basis: Accounting basis to retrieve – either ``"reported"`` or
            ``"pro_forma"`` (default).

    Returns:
        The metric’s value expressed in **billions** of US dollars.
    """
    return _get_statement_metric_value(statement_id, metric, basis)


@_tool
def calculate_equity(assets: float, liabilities: float) -> float:
    """Compute shareholders’ equity given assets and liabilities.

    Args:
        assets: Total assets (in billions USD).
        liabilities: Total liabilities (in billions USD).

    Returns:
        Shareholders’ equity calculated as ``assets – liabilities`` (in billions USD).
    """
    return _calculate_equity(assets, liabilities)


# ---------------------------------------------------------------------------
# Additional *exploratory* tools – not required for the optimal path.
# ---------------------------------------------------------------------------


@_tool
def list_available_metrics(statement_id: int) -> List[str]:
    """List all canonical metric names available for a given statement.

    Args:
        statement_id: Identifier of the balance-sheet statement.

    Returns:
        A list of metric names (strings) present for that statement.
    """
    return _list_available_metrics(statement_id)


@_tool
def get_reported_value(statement_id: int, metric: str) -> float:
    """Convenience wrapper to obtain the *reported* value of a metric.

    Args:
        statement_id: Identifier of the balance-sheet statement.
        metric: Metric name or alias whose **reported** basis value is desired.

    Returns:
        The metric’s reported value (in billions USD).
    """
    return _get_reported_value(statement_id, metric)


# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent wired with the wrappers above.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a *smolagents* ``ToolCallingAgent`` instance.

    Args:
        model_name: Chat-model identifier understood by ``smolagents`` / ``OpenAIModel``.
        api_key: API key for the model provider (if required).
        api_base: Optional override for the model’s API base URL.

    Returns:
        A fully-configured ``ToolCallingAgent`` capable of invoking the wrapped tools.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        find_company_id,
        get_balance_sheet_statement_id,
        get_statement_metric_value,
        calculate_equity,
        list_available_metrics,
        get_reported_value,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM-powered agent to answer the supplied financial question."""

    parser = argparse.ArgumentParser(description="Invoke the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID passed to OpenAIModel")
    parser.add_argument("--api_key", default=None, help="API key for the chat model (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate agent --------------------------------------------------
    agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Let the agent reason! --------------------------------------------
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 4️⃣  Persist artefacts --------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # `result` isn’t directly JSON-serialisable → capture salient parts only.
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
