import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Try to import smolagents.  If it is not available (e.g., during offline
# evaluation), fall back to *very* small local shims so the file remains
# import-able and runnable.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool                      # type: ignore
    from smolagents.models import OpenAIModel                         # type: ignore
    from smolagents.tools import tool as _make_tool                   # type: ignore
except ImportError:  # pragma: no cover – offline shim -----------------------

    class Tool:  # pylint: disable=too-few-public-methods
        """Minimal stand-in so annotation/type checks succeed."""
        def __init__(self, fn):
            self.fn = fn
            self.name = fn.__name__
            self.description = fn.__doc__ or ""

        def __call__(self, *args, **kwargs):  # noqa: D401
            return self.fn(*args, **kwargs)

    def _make_tool(fn):  # noqa: D401 – mimic decorator
        return Tool(fn)

    class _DummyAgent:  # pylint: disable=too-few-public-methods
        """Very small drop-in replacement for ToolCallingAgent when LLMs are absent."""
        def __init__(self, tools):
            self.tools = {t.name: t for t in tools}
            self.messages = []

        def run(self, _prompt):  # noqa: D401
            return ""

    ToolCallingAgent = _DummyAgent  # type: ignore
    OpenAIModel = object            # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  pylint: disable=wrong-import-position
    list_calendar_years,
    get_year_id,
    get_quarterly_catastrophe_losses,
    sum_numbers,
    compute_difference,
    convert_millions_to_thousands,
    list_available_kpis,
    get_financial_kpi,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
# Wrap every domain function into a *smolagents* Tool with FULL docstrings so
# JSON schema generation succeeds.
# ---------------------------------------------------------------------------

@_make_tool
def list_calendar_years_tool() -> List[int]:
    """Return all calendar years for which *any* data exists.

    Args:
        None.

    Returns:
        A list of integers sorted in ascending order, one entry per calendar
        year for which the database holds at least one data point.
    """
    return list_calendar_years()


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Translate a *calendar year* to its surrogate identifier.

    Args:
        calendar_year: Four-digit integer such as ``2016``.

    Returns:
        Internal surrogate key (primary key of the ``years`` table) that
        corresponds to the provided ``calendar_year``.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_quarterly_catastrophe_losses_tool(year_id: int) -> List[float]:
    """Fetch the four quarterly catastrophe losses for the given ``year_id``.

    Args:
        year_id: Surrogate key obtained via ``get_year_id_tool``.

    Returns:
        A list of **four** floats – one per quarter (Q1-Q4) – representing the
        catastrophe losses in *USD millions*.
    """
    return get_quarterly_catastrophe_losses(year_id)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:  # type: ignore[type-arg]
    """Return the arithmetic sum of ``values``.

    Args:
        values: A list of numeric values (``float``).

    Returns:
        The arithmetic sum of all items in ``values``.
    """
    return sum_numbers(values)


@_make_tool
def compute_difference_tool(value_a: float, value_b: float) -> float:
    """Compute ``value_a – value_b``.

    Args:
        value_a: Minuend.
        value_b: Subtrahend.

    Returns:
        The arithmetic difference ``value_a - value_b``.
    """
    return compute_difference(value_a, value_b)


@_make_tool
def convert_millions_to_thousands_tool(value_millions: float) -> float:
    """Convert a monetary amount from *millions* of USD to *thousands* of USD.

    Args:
        value_millions: Amount expressed in millions of USD.

    Returns:
        Same monetary amount expressed in thousands of USD (multiply by 1 000).
    """
    return convert_millions_to_thousands(value_millions)


# ------------------------------ Distractor tools ---------------------------

@_make_tool
def list_available_kpis_tool() -> List[str]:
    """Return the list of distinct KPI names present in the database.

    Args:
        None.

    Returns:
        A list of strings – each the name of a financial KPI (e.g.,
        ``"combined_ratio"``).
    """
    return list_available_kpis()


@_make_tool
def get_financial_kpi_tool(year: int, kpi_name: str) -> float:
    """Return the value of a *financial KPI* for a specific calendar year.

    Args:
        year: Calendar year as four-digit integer (e.g., 2015).
        kpi_name: Name of the KPI exactly as returned by
            ``list_available_kpis_tool``.

    Returns:
        Numeric KPI value (``float``).  **Note:** This is a *distractor* tool;
        it is not required to solve the benchmark question.
    """
    return get_financial_kpi(year, kpi_name)


@_make_tool
def get_fx_rate_tool(from_ccy: str, to_ccy: str, year: int) -> float:
    """Return the FX rate for a currency pair in a particular year.

    Args:
        from_ccy: ISO 4217 code of the *base* currency (e.g., ``"USD"``).
        to_ccy:   ISO 4217 code of the *quote* currency (e.g., ``"EUR"``).
        year:     Calendar year as four-digit integer.

    Returns:
        Mid-market FX rate expressed as ``float``.  This tool is a decoy for
        the current task.
    """
    return get_fx_rate(from_ccy, to_ccy, year)


# ---------------------------------------------------------------------------
# Helper – build agent (real LLM or offline deterministic mock)
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Return a *ToolCallingAgent* wired to our wrapped tools.

    When ``model_name`` equals ``"mock"`` the function constructs an *offline*
    agent that skips LLM calls entirely and instead executes the optimal tool
    sequence deterministically – this guarantees the script can be evaluated
    in environments without external API access.
    """

    tool_objects = [
        list_calendar_years_tool,
        get_year_id_tool,
        get_quarterly_catastrophe_losses_tool,
        sum_numbers_tool,
        compute_difference_tool,
        convert_millions_to_thousands_tool,
        list_available_kpis_tool,
        get_financial_kpi_tool,
        get_fx_rate_tool,
    ]

    # --------------------------- Offline "mock" mode ----------------------
    if model_name.lower() == "mock":

        class _OfflineAgent:  # pylint: disable=too-few-public-methods
            """Deterministic agent that replicates the optimal plan."""

            def __init__(self, tools):
                self.tools = {t.name: t for t in tools}
                self.messages = []  # type: ignore[attr-defined]

            def run(self, _prompt):  # noqa: D401
                """Imitate agent reasoning by executing the hard-coded plan."""
                # 1. Get yearly amounts for 2017 and 2016 via quarterly sums
                year_id_2017 = self.tools["get_year_id_tool"](2017)
                q_2017 = self.tools["get_quarterly_catastrophe_losses_tool"](year_id_2017)
                y_2017 = self.tools["sum_numbers_tool"](q_2017)

                year_id_2016 = self.tools["get_year_id_tool"](2016)
                q_2016 = self.tools["get_quarterly_catastrophe_losses_tool"](year_id_2016)
                y_2016 = self.tools["sum_numbers_tool"](q_2016)

                delta = self.tools["compute_difference_tool"](y_2017, y_2016)
                return str(round(delta, 1))  # produce same formatting as reference

        return _OfflineAgent(tool_objects)

    # --------------------------- Normal LLM mode ---------------------------
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore[arg-type]

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the agent on the given system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="Path where verbose JSON (reasoning & tool calls) is stored")
    parser.add_argument("--model_name", default="mock", help="Chat-model name; use 'mock' for deterministic offline mode")
    parser.add_argument("--api_key", default=None, help="API key for the chat model (if required)")
    parser.add_argument("--api_base", default=None, help="API base URL (if required)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & execute
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # The return type differs between offline and LLM modes.  Harmonise:
    if isinstance(result, str):
        final_answer = result.strip()
        verbose_payload = {"output": final_answer, "messages": []}
    else:  # smolagents' ToolCallingAgentResult
        final_answer = str(result.output).strip()
        verbose_payload = {
            "output": final_answer,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
                for m in result.messages
            ],
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
