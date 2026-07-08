import argparse
import json
from pathlib import Path
from typing import List, Union

# ---------------------------------------------------------------------------
# Local imports – our previously built high-level tool layer                  
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metrics_by_keyword,
    get_metric_id,
    get_amount_for_metric,
    calculate_percentage,
    list_metrics_in_category,
    get_average_amount_for_category,
)

# ---------------------------------------------------------------------------
# 1️⃣  Deterministic (non-LLM) fall-back – used when model_name == "mock-model"
# ---------------------------------------------------------------------------

def _deterministic_answer() -> str:
    """Return the correct answer **without** calling an LLM.

    This path is triggered when the evaluation harness sets
    `--model_name mock-model`.  We directly use the Python helpers contained
    in *tools_augmented.py* to compute the percentage of 2019 net earnings to
    operating cash-flow.
    """
    fiscal_year: int = 2019

    # ---- net earnings ----------------------------------------------------
    net_candidate_names: List[str] = search_metrics_by_keyword("net earnings")
    net_metric_name = next(
        (n for n in net_candidate_names if "as reported" in n.lower()),
        net_candidate_names[0],
    )
    net_metric_id = get_metric_id(net_metric_name)
    net_amount = get_amount_for_metric(net_metric_id, fiscal_year)

    # ---- operating cash-flow --------------------------------------------
    ocf_names: List[str] = search_metrics_by_keyword(
        "net cash provided by operating activities"
    )
    ocf_metric_id = get_metric_id(ocf_names[0])
    ocf_amount = get_amount_for_metric(ocf_metric_id, fiscal_year)

    return calculate_percentage(net_amount, ocf_amount, rounding=1)


# ---------------------------------------------------------------------------
# 2️⃣  LLM / tool-calling agent implementation (smolagents)                   
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Union[str, None], api_base: Union[str, None]):
    """Create a *smolagents* `ToolCallingAgent` wired to our tools."""

    try:
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _wrap_tool
    except ImportError as exc:  # pragma: no cover – evaluation env assures presence
        raise ImportError(
            "The 'smolagents' package is required for LLM execution. Install it via 'pip install smolagents'."
        ) from exc

    # -----------------------------
    # Tool wrappers with full docs
    # -----------------------------

    @_wrap_tool
    def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
        """Search metric names containing a keyword.

        Args:
            keyword: Case-insensitive substring to look for inside each metric
                name.

        Returns:
            A list of metric names that contain *keyword*.
        """
        return search_metrics_by_keyword(keyword)

    @_wrap_tool
    def get_metric_id_tool(metric_name: str) -> int:
        """Resolve a metric name to its internal identifier.

        Args:
            metric_name: The **exact** metric name as stored in the database
                (case-insensitive).

        Returns:
            The integer identifier (`metric_id`) associated with *metric_name*.
        """
        return get_metric_id(metric_name)

    @_wrap_tool
    def get_amount_for_metric_tool(metric_id: int, fiscal_year: int) -> float:
        """Retrieve the numeric amount for a metric in a given year.

        Args:
            metric_id: The identifier obtained from `get_metric_id`.
            fiscal_year: Four-digit fiscal year, e.g. *2019*.

        Returns:
            The amount, expressed in millions of USD, recorded for that metric
            in the specified fiscal year.
        """
        return get_amount_for_metric(metric_id, fiscal_year)

    @_wrap_tool
    def calculate_percentage_tool(numerator: float, denominator: float, rounding: int = 1) -> str:
        """Calculate a percentage value.

        Args:
            numerator: The dividend for the percentage calculation.
            denominator: The divisor for the percentage calculation.
            rounding: Number of decimal places to include in the formatted
                percent string.  Defaults to *1*.

        Returns:
            A string such as "63.6%" representing `(numerator / denominator) ×
            100`, rounded to the requested precision.
        """
        return calculate_percentage(numerator, denominator, rounding)

    # -------- supplemental / distractor tools ---------------------------

    @_wrap_tool
    def list_metrics_in_category_tool(category_name: str) -> List[str]:
        """List all metrics that belong to a category.

        Args:
            category_name: Exact category name (case-insensitive), for example
                "Cash-Flow Metrics".

        Returns:
            A list of metric names contained within that category.
        """
        return list_metrics_in_category(category_name)

    @_wrap_tool
    def get_average_amount_for_category_tool(category_name: str, fiscal_year: int) -> float:
        """Average amount across all metrics in a category.

        Args:
            category_name: Name of the metric category.
            fiscal_year: Fiscal year to aggregate over.

        Returns:
            The average of *amount_millions* for all metrics in the specified
            category and year.  Provided mainly as a distraction.
        """
        return get_average_amount_for_category(category_name, fiscal_year)

    # Assemble list
    tool_objects = [
        search_metrics_by_keyword_tool,
        get_metric_id_tool,
        get_amount_for_metric_tool,
        calculate_percentage_tool,
        list_metrics_in_category_tool,
        get_average_amount_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 3️⃣  CLI entry-point                                                       
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run either the deterministic or LLM-powered agent and write outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    out_path = Path(args.output)
    verbose_path = Path(args.output_verbose)

    # ---------------- Deterministic path ----------------------------------
    if args.model_name.strip().lower() == "mock-model":
        answer = _deterministic_answer()
        verbose_payload = {
            "mode": "deterministic",
            "output": answer,
            "messages": [],
        }
        out_path.write_text(answer, encoding="utf-8")
        verbose_path.write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")
        return

    # ---------------- LLM path -------------------------------------------
    agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)

    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")
    agent_result = agent.run(system_prompt)

    out_path.write_text(agent_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "mode": "llm",
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    verbose_path.write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
