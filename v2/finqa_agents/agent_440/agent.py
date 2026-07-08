import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Optional dependency – smolagents -------------------------------------------------
# ---------------------------------------------------------------------------
USE_SMOLAGENTS = True
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except Exception:  # pragma: no cover – keep script runnable when smolagents is absent
    USE_SMOLAGENTS = False

# ---------------------------------------------------------------------------
# Business-logic helpers from our augmented toolset
# ---------------------------------------------------------------------------
import tools_augmented as t  # provides the core Python functions

# ---------------------------------------------------------------------------
# Fallback implementation (no LLM – deterministic)
# ---------------------------------------------------------------------------

def _compute_answer_offline() -> str:
    """Return the correct answer by calling the underlying helper functions.

    This path is used when smolagents is not available **or** the caller passes
    `--model_name offline`.
    """
    pid = t.get_reporting_period_id(2007)
    aft = t.get_metric_after_tax_amount(pid, "UNREALIZED_LOSS")
    tax = t.get_metric_tax_effect(pid, "UNREALIZED_LOSS")
    answer = t.compute_pre_tax_amount(aft, tax)
    return str(answer)

# ---------------------------------------------------------------------------
# smolagents tool wrappers – exposed only if the package is available
# ---------------------------------------------------------------------------

if USE_SMOLAGENTS:

    @_tool
    def get_reporting_period_id_tool(fiscal_year: int) -> int:
        """Return the internal period identifier for a fiscal year.

        Args:
            fiscal_year: The fiscal year of interest (e.g., ``2007``).

        Returns:
            ``period_id`` – a surrogate primary key used by the database.
        """
        return t.get_reporting_period_id(fiscal_year)

    @_tool
    def list_metric_codes_tool(period_id: int) -> List[str]:
        """List *all* metric codes recorded for a reporting period.

        Args:
            period_id: Identifier obtained from ``get_reporting_period_id``.

        Returns:
            A list of metric-code strings.
        """
        return t.list_metric_codes(period_id)

    @_tool
    def get_metric_after_tax_amount_tool(period_id: int, metric_code: str) -> float:
        """Retrieve the after-tax amount for a metric in a given period.

        Args:
            period_id: Reporting-period identifier.
            metric_code: Metric code string (e.g., ``"UNREALIZED_LOSS"``).

        Returns:
            The after-tax amount (in millions of USD).
        """
        return t.get_metric_after_tax_amount(period_id, metric_code)

    @_tool
    def get_metric_tax_effect_tool(period_id: int, metric_code: str) -> float:
        """Return the tax provision / benefit associated with a metric.

        Args:
            period_id: Reporting-period identifier.
            metric_code: Metric code string.

        Returns:
            Tax effect in millions of USD (positive = provision, negative = benefit).
        """
        return t.get_metric_tax_effect(period_id, metric_code)

    @_tool
    def compute_pre_tax_amount_tool(after_tax_amount: float, tax_effect: float) -> float:
        """Convert an after-tax amount to its pre-tax equivalent.

        Args:
            after_tax_amount: Amount after tax (millions USD).
            tax_effect: Related tax effect (millions USD).

        Returns:
            Pre-tax amount rounded to one decimal place.
        """
        return t.compute_pre_tax_amount(after_tax_amount, tax_effect)

    # ---------------------------------------------------------------------
    # Distractor tools (not needed but available) --------------------------
    # ---------------------------------------------------------------------

    @_tool
    def get_fx_gain_after_tax_tool(period_id: int) -> float:
        """(Distractor) Return the after-tax foreign-exchange gain for a period.

        Args:
            period_id: Reporting-period identifier.

        Returns:
            After-tax FX gain in millions of USD.
        """
        return t.get_fx_gain_after_tax(period_id)

    @_tool
    def get_random_noise_metric_tool(period_id: int) -> float:
        """(Distractor) Return an arbitrary *noise* metric amount for a period.

        Args:
            period_id: Reporting-period identifier.

        Returns:
            A random metric amount (millions USD) that is **not** required for the answer.
        """
        return t.get_random_noise_metric(period_id)

# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Construct a *smolagents* ``ToolCallingAgent`` wired to our tool wrappers."""

    tool_objs = [
        get_reporting_period_id_tool,
        list_metric_codes_tool,
        get_metric_after_tax_amount_tool,
        get_metric_tax_effect_tool,
        compute_pre_tax_amount_tool,
        get_fx_gain_after_tax_tool,
        get_random_noise_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the QA agent (either offline or through an LLM) and save outputs."""

    parser = argparse.ArgumentParser(description="Run the QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="offline")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # Read the system prompt (not needed for offline mode but kept for parity)
    system_prompt = Path(args.system_prompt_file).read_text()

    run_offline = (args.model_name.lower() == "offline") or (not USE_SMOLAGENTS)

    if run_offline:
        final_answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "offline",
            "steps": [
                "get_reporting_period_id(2007)",
                "get_metric_after_tax_amount(pid, 'UNREALIZED_LOSS')",
                "get_metric_tax_effect(pid, 'UNREALIZED_LOSS')",
                "compute_pre_tax_amount(after_tax, tax) → answer",
            ],
            "answer": final_answer,
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)
        final_answer = str(run_result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "raw_agent_output": run_result.output,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore
                for m in run_result.messages
            ],
        }

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
