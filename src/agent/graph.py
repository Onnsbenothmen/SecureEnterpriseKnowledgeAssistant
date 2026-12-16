"""LangGraph agent orchestrating the secure RAG pipeline.

Flow::

    START -> identify_user -> get_permissions -> check_permissions
          -> check_guardrails -> rewrite_query -> search -> rerank_results
          -> check_results -> generate_answer -> finalize -> END

Any rejection branch goes to ``refuse`` and then ``finalize``.

Security: the agent never sends a permission set to the search tool and never
relies on the prompt to filter documents.  ``search_documents`` applies the RBAC
``where`` clause inside Chroma using the server-resolved ``user_id``.
"""

from __future__ import annotations

import asyncio
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Literal

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.agent.guardrails import detect_prompt_injection
from src.agent.llm import LLM, REFUSAL_ANSWER, create_llm
from src.agent.prompts import format_context, render_answer_messages
from src.agent.state import AgentState
from src.agent.toolbox import Toolbox, ToolboxError, create_toolbox
from src.config import Settings, get_settings
from src.schemas import AgentResult, Citation, SearchResultItem

INJECTION_REFUSAL = (
    "Je ne peux pas traiter cette demande : elle tente de modifier mes "
    "instructions ou mes permissions."
)
UNKNOWN_USER_REFUSAL = (
    "Identifiant utilisateur inconnu. Aucun document ne peut être recherché."
)
EMPTY_USER_REFUSAL = "Un identifiant utilisateur est requis pour rechercher des documents."
LLM_ERROR_ANSWER = (
    "Le service de génération est momentanément indisponible. "
    "Veuillez réessayer ou consulter les sources retrouvées."
)

_CITATION_RE = re.compile(r"\[[^\[\]\n]*\|[^\[\]\n]*\|[^\[\]\n]*\|[^\[\]\n]*\]")
_POLITE_PREFIX_RE = re.compile(
    r"^(peux-tu|pouvez-vous|pourrais-tu|pourriez-vous|merci de)\s+", re.IGNORECASE
)
_QUESTION_PREFIX_RE = re.compile(
    r"^(me|nous)\s+(dire|expliquer|indiquer|rappeler)\s+", re.IGNORECASE
)

_REFUSAL_BY_ERROR = {
    "prompt_injection": INJECTION_REFUSAL,
    "invalid_user": EMPTY_USER_REFUSAL,
    "unknown_user": UNKNOWN_USER_REFUSAL,
    "no_results": REFUSAL_ANSWER,
}


def heuristic_rewrite(question: str) -> str:
    """Light deterministic query cleanup (no LLM call required)."""
    text = " ".join(question.split())
    text = _POLITE_PREFIX_RE.sub("", text)
    text = _QUESTION_PREFIX_RE.sub("", text)
    if not text:
        return question.strip()
    if text[-1] not in "?!.":
        text += " ?"
    return text


def _sort_key(item: dict[str, Any]) -> float:
    rerank_score = item.get("rerank_score")
    if rerank_score is not None:
        return float(rerank_score)
    return float(item.get("score", 0.0))


def _dedupe_and_sort(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for item in results:
        key = str(item.get("chunk_id") or item.get("citation") or item.get("doc_id"))
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    unique.sort(key=_sort_key, reverse=True)
    return unique


def _has_relevant_result(
    results: list[dict[str, Any]], min_score: float = 0.5
) -> bool:
    """Reject a search that returned only weak, unrelated authorized passages."""
    return any(
        float(item.get("rerank_score") if item.get("rerank_score") is not None else item.get("score", 0.0))
        >= min_score
        for item in results
    )


def _validate_answer_citations(
    answer: str, retrieved: list[dict[str, Any]]
) -> tuple[str, list[Citation]]:
    """Remove hallucinated citations and return the verified ones.

    Only citations that exactly match a retrieved passage are kept.  If the LLM
    forgot to cite anything, the top sources are appended.
    """
    allowed: dict[str, dict[str, Any]] = {
        str(item.get("citation", "")): item
        for item in retrieved
        if item.get("citation")
    }
    cleaned = _CITATION_RE.sub(
        lambda match: match.group(0) if match.group(0) in allowed else "", answer
    )
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip()

    # A small model may repeat only the first sentence of the refusal message.
    if cleaned.startswith(REFUSAL_ANSWER.split(".")[0]):
        return REFUSAL_ANSWER, []

    found = [citation for citation in allowed if citation in cleaned]
    if not found and cleaned and cleaned.strip() != REFUSAL_ANSWER:
        top = retrieved[:3]
        lines = [
            str(item.get("citation"))
            for item in top
            if item.get("citation")
        ]
        if lines:
            cleaned += "\n\nSources :\n" + "\n".join(f"- {line}" for line in lines)
            found = lines

    citations: list[Citation] = []
    for citation in found:
        item = allowed[citation]
        citations.append(
            Citation(
                doc_id=str(item.get("doc_id", "")),
                title=str(item.get("title", "")),
                version=str(item.get("version", "")),
                section=str(item.get("section", "")),
                chunk_id=str(item.get("chunk_id", "")),
                citation=citation,
                page_number=item.get("page_number"),
            )
        )
    return cleaned, citations


def build_graph(
    toolbox: Toolbox,
    settings: Settings | None = None,
    llm: LLM | None = None,
    top_k: int | None = None,
) -> CompiledStateGraph:
    """Build (but do not execute) the async LangGraph agent."""
    settings = settings or get_settings()
    llm = llm or create_llm(settings)
    effective_top_k = top_k or settings.default_top_k

    async def identify_user(state: AgentState) -> dict[str, Any]:
        user_id = (state.get("user_id") or "").strip()
        debug = dict(state.get("debug") or {})
        debug.update(
            {
                "transport": toolbox.name,
                "llm": llm.name,
                "top_k": effective_top_k,
                "reranker_enabled": settings.reranker_enabled,
                "reranker_backend": settings.reranker_backend,
            }
        )
        if not user_id:
            return {
                "user_id": user_id,
                "refused": True,
                "error": "invalid_user",
                "debug": debug,
            }
        return {"user_id": user_id, "debug": debug}

    async def get_permissions(state: AgentState) -> dict[str, Any]:
        if state.get("refused"):
            return {}
        try:
            response = await toolbox.get_user_permissions(state["user_id"])
        except ToolboxError as exc:
            return {"refused": True, "error": f"tool_error:{exc}"}
        if not response.found or response.permissions is None:
            return {"refused": True, "error": "unknown_user"}
        debug = dict(state.get("debug") or {})
        debug["permissions"] = response.permissions.model_dump()
        return {"permissions": response.permissions.model_dump(), "debug": debug}

    def route_after_permissions(state: AgentState) -> Literal["refuse", "check_guardrails"]:
        return "refuse" if state.get("refused") else "check_guardrails"

    async def check_guardrails(state: AgentState) -> dict[str, Any]:
        verdict = detect_prompt_injection(state.get("question", ""))
        debug = dict(state.get("debug") or {})
        debug["injection_patterns"] = verdict.patterns
        update: dict[str, Any] = {
            "injection_detected": verdict.flagged,
            "sanitized_question": verdict.sanitized_question,
            "debug": debug,
        }
        if verdict.should_refuse:
            update.update({"refused": True, "error": "prompt_injection"})
        return update

    def route_after_guardrails(state: AgentState) -> Literal["refuse", "rewrite_query"]:
        return "refuse" if state.get("refused") else "rewrite_query"

    async def rewrite_query(state: AgentState) -> dict[str, Any]:
        question = state.get("sanitized_question") or state.get("question", "")
        return {"rewritten_query": heuristic_rewrite(question)}

    async def search(state: AgentState) -> dict[str, Any]:
        query = state.get("rewritten_query") or state.get("question", "")
        try:
            response = await toolbox.search_documents(
                query, state["user_id"], effective_top_k
            )
        except ToolboxError as exc:
            return {"refused": True, "error": f"tool_error:{exc}"}
        retrieved = [item.model_dump() for item in response.results]
        debug = dict(state.get("debug") or {})
        debug.update(
            {
                "requested_version": response.requested_version,
                "effective_status": response.effective_status,
                "search_message": response.message,
                "search_error": response.error,
                "retrieved": [
                    {
                        "doc_id": item.doc_id,
                        "chunk_id": item.chunk_id,
                        "citation": item.citation,
                        "score": item.score,
                        "rerank_score": item.rerank_score,
                    }
                    for item in response.results
                ],
            }
        )
        update: dict[str, Any] = {"retrieved": retrieved, "debug": debug}
        if response.error and response.error not in {"empty_query"}:
            update.update({"refused": True, "error": f"search_error:{response.error}"})
        return update

    async def rerank_results(state: AgentState) -> dict[str, Any]:
        # The search tool already applies the configured reranker.  This node
        # finalises ordering, removes duplicates and enforces the context size.
        ranked = _dedupe_and_sort(state.get("retrieved", []))[:effective_top_k]
        return {"retrieved": ranked}

    def route_after_results(state: AgentState) -> Literal["generate_answer", "refuse"]:
        if state.get("refused"):
            return "refuse"
        return (
            "generate_answer"
            if _has_relevant_result(
                state.get("retrieved", []), settings.answer_min_score
            )
            else "refuse"
        )

    async def generate_answer(state: AgentState) -> dict[str, Any]:
        retrieved = state.get("retrieved", [])
        if not retrieved:
            return {"refused": True, "error": "no_results"}
        context = format_context(retrieved)
        messages = render_answer_messages(state.get("question", ""), context)
        try:
            answer = llm.generate(messages)
        except Exception as exc:  # defensive boundary around external services
            debug = dict(state.get("debug") or {})
            debug["llm_error"] = str(exc)
            return {"answer": LLM_ERROR_ANSWER, "error": "llm_error", "debug": debug}
        return {"answer": answer}

    async def refuse(state: AgentState) -> dict[str, Any]:
        error = state.get("error") or "no_results"
        message = _REFUSAL_BY_ERROR.get(error)
        if message is None:
            if error.startswith("tool_error") or error.startswith("search_error"):
                message = REFUSAL_ANSWER
            else:
                message = state.get("debug", {}).get("search_message") or REFUSAL_ANSWER
        return {"refused": True, "answer": message, "citations": [], "retrieved": []}

    async def finalize(state: AgentState) -> dict[str, Any]:
        retrieved = state.get("retrieved", [])
        answer = state.get("answer", "")
        citations: list[Citation] = []
        if state.get("refused"):
            if not answer:
                answer = _REFUSAL_BY_ERROR.get(state.get("error") or "", REFUSAL_ANSWER)
            retrieved = []
        else:
            if not answer:
                answer = REFUSAL_ANSWER
            answer, citations = _validate_answer_citations(answer, retrieved)
        return {
            "answer": answer,
            "citations": [citation.model_dump() for citation in citations],
            "retrieved": retrieved,
        }

    builder = StateGraph(AgentState)
    builder.add_node("identify_user", identify_user)
    builder.add_node("get_permissions", get_permissions)
    builder.add_node("check_guardrails", check_guardrails)
    builder.add_node("rewrite_query", rewrite_query)
    builder.add_node("search", search)
    builder.add_node("rerank_results", rerank_results)
    builder.add_node("generate_answer", generate_answer)
    builder.add_node("refuse", refuse)
    builder.add_node("finalize", finalize)

    builder.add_edge(START, "identify_user")
    builder.add_edge("identify_user", "get_permissions")
    builder.add_conditional_edges(
        "get_permissions",
        route_after_permissions,
        {"refuse": "refuse", "check_guardrails": "check_guardrails"},
    )
    builder.add_conditional_edges(
        "check_guardrails",
        route_after_guardrails,
        {"refuse": "refuse", "rewrite_query": "rewrite_query"},
    )
    builder.add_edge("rewrite_query", "search")
    builder.add_edge("search", "rerank_results")
    builder.add_conditional_edges(
        "rerank_results",
        route_after_results,
        {"generate_answer": "generate_answer", "refuse": "refuse"},
    )
    builder.add_edge("generate_answer", "finalize")
    builder.add_edge("refuse", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile()


def _state_to_result(state: AgentState) -> AgentResult:
    retrieved = [SearchResultItem.model_validate(item) for item in state.get("retrieved", [])]
    citations = [Citation.model_validate(item) for item in state.get("citations", [])]
    return AgentResult(
        user_id=state.get("user_id", ""),
        question=state.get("original_question") or state.get("question", ""),
        answer=state.get("answer", ""),
        citations=citations,
        refused=bool(state.get("refused", False)),
        injection_detected=bool(state.get("injection_detected", False)),
        rewritten_query=state.get("rewritten_query"),
        retrieved=retrieved,
        debug=state.get("debug", {}),
        error=state.get("error"),
    )


async def run_agent_async(
    user_id: str,
    question: str,
    *,
    settings: Settings | None = None,
    llm: LLM | None = None,
    toolbox: Toolbox | None = None,
    top_k: int | None = None,
) -> AgentResult:
    """Run the agent inside an existing event loop."""
    settings = settings or get_settings()
    llm = llm or create_llm(settings)
    toolbox = toolbox or create_toolbox(settings)
    graph = build_graph(toolbox, settings, llm, top_k)
    initial: AgentState = {
        "user_id": user_id,
        "question": question,
        "original_question": question,
        "sanitized_question": question,
        "effective_status": settings.default_status,
        "refused": False,
        "injection_detected": False,
        "retrieved": [],
        "citations": [],
        "debug": {},
    }
    async with toolbox:
        state = await graph.ainvoke(initial)
    return _state_to_result(state)


def run_agent(
    user_id: str,
    question: str,
    *,
    settings: Settings | None = None,
    llm: LLM | None = None,
    toolbox: Toolbox | None = None,
    top_k: int | None = None,
) -> AgentResult:
    """Synchronous wrapper around :func:`run_agent_async`.

    Works from scripts and Streamlit (no running loop) and from an already
    running loop (e.g. notebooks) by delegating to a worker thread.
    """
    coroutine = run_agent_async(
        user_id,
        question,
        settings=settings,
        llm=llm,
        toolbox=toolbox,
        top_k=top_k,
    )
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coroutine)
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coroutine).result()
