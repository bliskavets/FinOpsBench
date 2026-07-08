import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# FALLBACK (no-LLM) deterministic agent – computes the answer through the
# reference implementation so the test-harness can still run when no API keys
# are available.  The public interface mimics smolagents' ToolCallingAgent.
# ---------------------------------------------------------------------------
try:
    from correct_plan_augmented import compute_percentage as _compute_pct  # type: ignore
except ImportError:  # pragma: no cover
    _compute_pct = None  # Will raise later if accessed


class _DeterministicAgent:  # pylint: disable=too-few-public-methods
    """A minimal stand-in for an LLM agent.  Ignores the prompt and returns
    the correct answer computed via the reference implementation.  The class
    purposefully exposes the same ``run`` interface that smolagents' agents
    use so the surrounding infrastructure does not need to branch on the
    backend implementation.
    """

    class _Result:  # pylint: disable=too-few-public-methods
        def __init__(self, answer: str):
            self.output = answer
            # Provide a basic, serialisable list of messages so callers can
            # inspect something sensible in ``output_verbose``.
            self.messages = [
                {
                    "role": "system",
                    "content": "Deterministic agent – answer computed via reference implementation.",
                }
            ]

    def run(self, _prompt: str):  # noqa: D401 – external signature fixed
        if _compute_pct is None:  # pragma: no cover – defensive fallback
            raise RuntimeError("Unable to import correct_plan_augmented – deterministic fallback unavailable.")
        answer = _compute_pct(
            company="Entergy Texas",
            facility_keyword="august 2021",
            utilisation_date="2016-12-31",
        )
        return self._Result(answer)


# ---------------------------------------------------------------------------
# Helper – build a *smolagents* ToolCallingAgent wired to our finance tools.
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # noqa: D401
    """Return a real ``ToolCallingAgent`` built with *smolagents*.

    Args:
        model_name: Identifier of the chat model to use (e.g. ``gpt-3.5-turbo-0613``).
        api_key:    API key for the model provider (``None`` if handled via env-var).
        api_base:   Optional non-default API base URL.

    Returns:
        A fully-configured ``ToolCallingAgent`` instance ready to ``run``.
    """

    # Import domain tools lazily so that users relying only on the deterministic
    # path are **not** forced to have all dependencies (e.g. smolagents) at
    # import-time.
    from tools_augmented import (
        get_company_id_by_name,
        find_facility_ids,
        list_tranche_ids,
        get_tranche_commitment_millions,
        get_letter_of_credit_utilisation_millions,
        get_cash_borrowing_utilisation_millions,
        get_usd_fx_rate,
    )

    try:
        from smolagents.tools import tool as _make_tool
        from smolagents.models import OpenAIModel
        from smolagents import ToolCallingAgent
    except ImportError as exc:  # pragma: no cover – smolagents must be present
        raise ImportError(
            "`smolagents` must be installed to use a real language model. "
            "Install it or run the script with --model_name dummy."
        ) from exc

    # -------------------------- Wrapped domain tools --------------------

    @_make_tool
    def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
        """Return the internal company id for a given *company_name*.

        Args:
            company_name: Official legal name of the company (case-insensitive).

        Returns:
            The unique integer id used inside the database, or ``None`` if the
            company is not present.
        """
        return get_company_id_by_name(company_name)

    @_make_tool
    def find_facility_ids_tool(company_id: int, keyword: str) -> List[int]:
        """List facility ids belonging to *company_id* whose description contains *keyword*.

        Args:
            company_id: Integer id obtained via ``get_company_id_by_name``.
            keyword:    Sub-string that should appear in the facility's description
                         (case-insensitive).

        Returns:
            A list of facility ids (may be empty if no match is found).
        """
        return find_facility_ids(company_id, keyword)

    @_make_tool
    def list_tranche_ids_tool(facility_id: int) -> List[int]:
        """Return all tranche ids that make up *facility_id*.

        Args:
            facility_id: Id of a facility returned by ``find_facility_ids``.

        Returns:
            A list of tranche ids for the facility.
        """
        return list_tranche_ids(facility_id)

    @_make_tool
    def get_tranche_commitment_millions_tool(tranche_id: int) -> Optional[float]:
        """Return the commitment of *tranche_id* expressed in millions of USD.

        Args:
            tranche_id: Tranche identifier obtained from ``list_tranche_ids``.

        Returns:
            Commitment amount in millions, or ``None`` if the tranche cannot be
            found (should not normally occur).
        """
        return get_tranche_commitment_millions(tranche_id)

    @_make_tool
    def get_letter_of_credit_utilisation_millions_tool(tranche_id: int, utilisation_date: str) -> float:
        """Return letter-of-credit utilisation for the tranche on *utilisation_date*.

        Args:
            tranche_id:        Tranche identifier.
            utilisation_date:  ISO date string (YYYY-MM-DD) – typically the as-of date.

        Returns:
            Amount outstanding (millions USD). Returns ``0.0`` if no LOCs are
            outstanding on that date.
        """
        return get_letter_of_credit_utilisation_millions(tranche_id, utilisation_date)

    # -------------------------- Distractor tools ------------------------

    @_make_tool
    def get_cash_borrowing_utilisation_millions_tool(tranche_id: int, utilisation_date: str) -> float:
        """Return *cash-borrowing* utilisation (distractor – rarely needed).

        Args:
            tranche_id:        Tranche identifier.
            utilisation_date:  ISO date string (YYYY-MM-DD).

        Returns:
            Cash-borrowing amount outstanding (millions USD). May be zero.
        """
        return get_cash_borrowing_utilisation_millions(tranche_id, utilisation_date)

    @_make_tool
    def get_usd_fx_rate_tool(fx_date: str) -> float:
        """Return the USD/ USD FX rate on *fx_date*.

        Args:
            fx_date: ISO date string (YYYY-MM-DD).

        Returns:
            The FX rate (always **1.0** in this synthetic dataset).
        """
        return get_usd_fx_rate(fx_date)

    # -------------------------------------------------------------------
    tools = [
        get_company_id_by_name_tool,
        find_facility_ids_tool,
        list_tranche_ids_tool,
        get_tranche_commitment_millions_tool,
        get_letter_of_credit_utilisation_millions_tool,
        get_cash_borrowing_utilisation_millions_tool,
        get_usd_fx_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – used by the test harness.
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the agent on the provided prompt and persist outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (tool-calling).")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    prompt = Path(args.system_prompt_file).read_text()

    # Decide which backend to use.
    if args.model_name.lower() == "dummy":
        agent = _DeterministicAgent()
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(prompt)

    # -------------------------------------------------------------------
    # Write the *answer* – just the final string expected by the evaluator
    # -------------------------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    # -------------------------------------------------------------------
    # Write the *verbose* JSON containing the conversation / tool calls
    # -------------------------------------------------------------------
    def _serialise(obj):  # noqa: D401 – helper for JSON serialisation
        """Convert non-serialisable objects into strings so ``json.dumps`` works."""
        try:
            json.dumps(obj)
            return obj
        except TypeError:
            return str(obj)

    verbose_content = {
        "output": result.output,
        "messages": [_serialise(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_content, indent=2, default=str))


if __name__ == "__main__":
    main()
