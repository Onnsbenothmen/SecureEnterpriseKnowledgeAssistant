"""Helpers shared by the per-department document catalogs."""

from __future__ import annotations

from typing import Any

Section = dict[str, Any]
Faq = dict[str, str]
Document = dict[str, Any]


def sec(heading: str, *paragraphs: str) -> Section:
    """Build a markdown section (heading + paragraphs)."""
    return {"heading": heading, "paragraphs": list(paragraphs)}


def faq(question: str, answer: str) -> Faq:
    """Build one question / reference-answer pair attached to a document."""
    return {"question": question, "answer": answer}


def version(
    *,
    version: str,
    status: str,
    date: str,
    confidentiality: str,
    summary: str,
    sections: list[Section],
    faqs: list[Faq],
    secret_terms: list[str] | None = None,
) -> dict[str, Any]:
    """Build one version of a logical document."""
    return {
        "version": version,
        "status": status,
        "date": date,
        "confidentiality": confidentiality,
        "summary": summary,
        "sections": sections,
        "faqs": faqs,
        "secret_terms": secret_terms or [],
    }


def doc(
    *,
    doc_id: str,
    title: str,
    department: str,
    owner: str,
    tags: list[str],
    versions: list[dict[str, Any]],
) -> Document:
    """Wrap one logical document with its versions."""
    return {
        "doc_id": doc_id,
        "title": title,
        "department": department,
        "owner": owner,
        "tags": tags,
        "versions": versions,
    }


def single(
    *,
    doc_id: str,
    title: str,
    department: str,
    confidentiality: str,
    owner: str,
    date: str,
    tags: list[str],
    summary: str,
    sections: list[Section],
    faqs: list[Faq],
    secret_terms: list[str] | None = None,
) -> Document:
    """Build a one-version, current document."""
    return doc(
        doc_id=doc_id,
        title=title,
        department=department,
        owner=owner,
        tags=tags,
        versions=[
            version(
                version="1.0",
                status="current",
                date=date,
                confidentiality=confidentiality,
                summary=summary,
                sections=sections,
                faqs=faqs,
                secret_terms=secret_terms,
            )
        ],
    )
