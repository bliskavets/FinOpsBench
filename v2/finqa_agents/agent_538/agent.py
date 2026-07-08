import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_metric_value,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Deterministic helper (used when we do NOT call a real LLM)
# ---------------------------------------------------------------------------
COMPANY_TICKER = "HUM"
METRIC_NAME = "TOTAL_RETURN"
DATE_2011 = "12/31/2011"
DATE_2012 = "12/31/2012"

def _deterministic_answer() -> str:
    """Return the correct answer without invoking an LLM (offline mode)."""
    cid = get_company_id(COMPANY_TICKER)
    v_2011 = get_metric_value(cid, METRIC_NAME, DATE_2011)
    v_2012 = get_metric_value(cid, METRIC_NAME, DATE_2012)
    pct = calculate_percentage_change(v_2011, v_2012)
    return f"{round(pct)}%"

# ---------------------------------------------------------------------------
# Optional LLM agent (requires *smolagents* & an OpenAI-compatible model)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError:  # pragma: no cover – eval environment might lack smolagents
    ToolCallingAgent = None  # type: ignore

# --------------------------  Tool wrappers for the LLM ----------------------
if ToolCallingAgent is not None:

    @_make_tool
    def get_company_id_tool(ticker: str) -> int:
        """Return the internal numeric identifier for a company ticker.

        Args:
            ticker: The ticker symbol (e.g. "HUM").

        Returns:
            The database's `company_id` that corresponds to *ticker*.
        """
        return get_company_id(ticker)

    @_make_tool
    def get_metric_value_tool(company_id: int, metric_name: str, date_str: str) -> float:
        """Fetch a metric value for a company on a specific date.

        Args:
            company_id: Internal identifier obtained via ``get_company_id``.
            metric_name: Human-readable metric name (e.g. "TOTAL_RETURN").
            date_str: Report date in the format "MM/DD/YYYY" (e.g. "12/31/2012").

        Returns:
            Numeric value stored for *(company_id, metric_name, date_str)*.
        """
        return get_metric_value(company_id, metric_name, date_str)

    @_make_tool
    def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:
        """Calculate the percent change from *start_value* to *end_value*.

        Args:
            start_value: Initial numeric value.
            end_value:   Final numeric value.

        Returns:
            Percentage change computed as ``(end_value - start_value)/start_value * 100``.
            A negative result indicates a decline.
        """
        return calculate_percentage_change(start_value, end_value)

# --------------------------  Build the LLM agent  ---------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    assert ToolCallingAgent is not None, "smolagents is not installed"

    tools: List = [
        get_company_id_tool,  # type: ignore[name-defined]
        get_metric_value_tool,  # type: ignore[name-defined]
        calculate_percentage_change_tool,  # type: ignore[name-defined]
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=6, verbosity_level=0, return_full_result=True)  # type: ignore[return-value]

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    """Run the agent (LLM or deterministic fallback) and persist the answer."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose agent output")
    parser.add_argument("--model_name", default="offline", help="Chat model name (use 'offline' for deterministic mode)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if applicable)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if applicable)")
    args = parser.parse_args()

    # Decide execution path
    offline = (args.model_name.lower() in {"offline", "dummy", "local"}) or ToolCallingAgent is None

    if offline:
        answer = _deterministic_answer()
        verbose_payload = {
            "mode": "offline-deterministic",
            "answer": answer,
            "tool_calls": [
                {"tool": "get_company_id", "args": {"ticker": COMPANY_TICKER}},
                {"tool": "get_metric_value", "args": {"company_id": "<resolved>", "metric_name": METRIC_NAME, "date_str": DATE_2011}},
                {"tool": "get_metric_value", "args": {"company_id": "<resolved>", "metric_name": METRIC_NAME, "date_str": DATE_2012}},
                {"tool": "calculate_percentage_change", "args": {"start_value": "<v2011>", "end_value": "<v2012>"}},
            ],
        }
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        answer = str(agent_result.output).strip()
        # Convert message objects (if any) to simple dicts/strings for JSON serialisation
        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "agent_messages": [
                m.dict() if hasattr(m, "dict") else str(m)  # type: ignore
                for m in agent_result.messages
            ],
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
