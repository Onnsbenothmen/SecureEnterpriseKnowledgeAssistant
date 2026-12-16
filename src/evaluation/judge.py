"""LLM-as-judge metrics: faithfulness, answer relevancy, factual agreement."""

from __future__ import annotations

import json
import math
import re


def _ask_json(judge, instruction: str, content: str) -> dict | None:
    reply = judge.generate(
        [{"role": "system", "content": instruction}, {"role": "user", "content": content}]
    )
    match = re.search(r"\{.*\}", reply, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def faithfulness(judge, answer: str, context: str) -> float | None:
    """Share of the answer's claims that the retrieved context supports."""
    data = _ask_json(
        judge,
        "Découpe la RÉPONSE en affirmations courtes. Pour chacune, indique si le CONTEXTE "
        'l\'appuie. Réponds en JSON : {"claims": [{"claim": "...", "supported": true}]}',
        f"CONTEXTE:\n{context}\n\nRÉPONSE:\n{answer}",
    )
    claims = (data or {}).get("claims")
    if not isinstance(claims, list) or not claims:
        return None
    return sum(isinstance(c, dict) and c.get("supported") is True for c in claims) / len(claims)


def correctness(judge, question: str, answer: str, reference: str) -> float | None:
    """1 if the answer states the same facts as the reference answer, else 0."""
    data = _ask_json(
        judge,
        "La RÉPONSE donne-t-elle les mêmes faits que la RÉFÉRENCE pour la QUESTION ? "
        'Réponds en JSON : {"correct": true}',
        f"QUESTION: {question}\nRÉFÉRENCE: {reference}\nRÉPONSE: {answer}",
    )
    value = (data or {}).get("correct")
    return float(value) if isinstance(value, bool) else None


def answer_relevancy(judge, embedder, question: str, answer: str) -> float | None:
    """Mean cosine between the question and 3 questions generated from the answer."""
    data = _ask_json(
        judge,
        "Écris 3 questions auxquelles ce texte répond. "
        'Réponds en JSON : {"questions": ["...", "...", "..."]}',
        answer,
    )
    questions = (data or {}).get("questions")
    if not isinstance(questions, list) or not questions:
        return None
    target = embedder.embed_query(question)

    def cosine(a, b):
        norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
        return sum(x * y for x, y in zip(a, b, strict=True)) / norm if norm else 0.0

    scores = [cosine(target, embedder.embed_query(str(q))) for q in questions[:3]]
    return sum(scores) / len(scores)
