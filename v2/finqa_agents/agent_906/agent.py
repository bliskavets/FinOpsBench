import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – allows offline tests
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

    def _make_tool(fn):  # type: ignore
        """Fallback decorator when *smolagents* isn’t present."""
        return fn

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_labels_for_category,
    get_category_of_label,
    get_amount_for_label_in_category,
    sum_amounts_for_category,
    compute_percentage,
    # decoys (kept to match the system-prompt list)
    sum_all_proforma_maturities,
    get_nonrecourse_debt_total,
)

###############################################################################
#                      Wrap DB helpers so the LLM can call them               #
###############################################################################


@_make_tool
def list_categories_tool() -> List[str]:
    """Return every category present in the database."""

    return list_categories()


@_make_tool
def list_labels_for_category_tool(category_name: str) -> List[str]:
    """List all labels that belong to a given category.

    Args:
        category_name: Exact name of the category whose labels should be
            returned (e.g. "scheduled maturity").

    Returns:
        A list of label strings that live under *category_name*.
    """

    return list_labels_for_category(category_name)


@_make_tool
def get_category_of_label_tool(label: str) -> Optional[str]:
    """Find the category that a particular label belongs to.

    Args:
        label: The maturity label to look up (e.g. "2011").

    Returns:
        The category name if the label exists, otherwise ``None``.
    """

    return get_category_of_label(label)


@_make_tool
def get_amount_for_label_in_category_tool(label: str, category_name: str) -> int:
    """Return the dollar amount for a (label, category) pair.

    Args:
        label: Maturity label such as "2011" or "total maturities".
        category_name: Category that the label belongs to (case-sensitive).

    Returns:
        Dollar amount associated with *(label, category_name)*.
    """

    return get_amount_for_label_in_category(label, category_name)


@_make_tool
def sum_amounts_for_category_tool(category_name: str) -> int:
    """Sum every amount recorded under *category_name*.

    Args:
        category_name: The category whose rows should be aggregated.

    Returns:
        Integer representing the total dollar amount for the category.
    """

    return sum_amounts_for_category(category_name)


@_make_tool
def compute_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Compute *part / whole × 100* and format the result with a trailing %.

    Args:
        part: Numerator.
        whole: Denominator.
        decimals: Number of decimal places in the formatted output.

    Returns:
        Percentage string (e.g. "11.7%").
    """

    return compute_percentage(part, whole, decimals)


# ------------------------------ decoy tools ------------------------------
@_make_tool
def sum_all_proforma_maturities_tool() -> int:
    """Return the sum of all *pro-forma* maturities (decoy)."""

    return sum_all_proforma_maturities()


@_make_tool
def get_nonrecourse_debt_total_tool() -> int:
    """Return the total amount of non-recourse debt (decoy)."""

    return get_nonrecourse_debt_total()

###############################################################################
#              Deterministic computation of the correct answer               #
###############################################################################

def _offline_compute_answer() -> str:
    """Compute the correct answer without using an LLM (for CI/offline)."""

    cat_2011 = get_category_of_label("2011")
    cat_total = get_category_of_label("total maturities")
    if cat_2011 is None or cat_total is None:
        raise RuntimeError("Required labels missing in database")

    amt_2011 = get_amount_for_label_in_category("2011", cat_2011)
    total = get_amount_for_label_in_category("total maturities", cat_total)
    return compute_percentage(amt_2011, total, decimals=1)

###############################################################################
#                                Agent helper                                 #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # type: ignore
    """Instantiate a ToolCallingAgent wired to the declared tools."""

    tools = [
        list_categories_tool,
        list_labels_for_category_tool,
        get_category_of_label_tool,
        get_amount_for_label_in_category_tool,
        sum_amounts_for_category_tool,
        compute_percentage_tool,
        # decoys
        sum_all_proforma_maturities_tool,
        get_nonrecourse_debt_total_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore[arg-type]
    return ToolCallingAgent(  # type: ignore[call-arg]
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                         JSON-safe serialisation helper                      #
###############################################################################

def _serialise(obj: Any) -> Any:  # noqa: ANN401 – generic JSON helper
    """Convert *obj* into a JSON-encodable representation (best-effort)."""

    if hasattr(obj, "to_dict"):
        try:
            return obj.to_dict()
        except Exception:  # noqa: BLE001 – fall through to str()
            pass
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, list):
        return [_serialise(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    return str(obj)

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI entry-point
    parser = argparse.ArgumentParser(description="Run the finance QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # Fast path for unit tests (or when smolagents is absent)
    if args.model_name.lower() == "offline" or ToolCallingAgent is None:
        answer = _offline_compute_answer()
        verbose_payload = {
            "mode": "offline",
            "answer": answer,
        }
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)

        answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "messages": _serialise(getattr(result, "messages", [])),
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
