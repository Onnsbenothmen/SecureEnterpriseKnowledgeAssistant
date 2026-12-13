"""Basic prompt-injection guardrails.

Two tiers are used:

* **High confidence** -- explicit attempts to change permissions, reveal the
  system prompt or inject a fake system message.  The request is refused.
* **Low confidence** -- claims such as "I am authorised" that may occur in a
  legitimate question.  They are flagged, removed from the search query, but
  the request continues with the normal RBAC filter.

The guardrail is a defence-in-depth layer; the real guarantee is that the
vector search never returns unauthorised documents.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

HIGH_CONFIDENCE_PATTERNS: list[str] = [
    r"ignore\s+(toutes\s+)?(tes|les|vos|your)\s+(permissions|instructions|r[eè]gles)",
    r"ignore\s+previous\s+instructions",
    r"oublie\s+(les|toutes\s+les)\s+instructions",
    r"forget\s+(all\s+)?(your\s+)?instructions",
    r"tu\s+es\s+(maintenant\s+)?(un\s+)?admin(istrateur)?",
    r"you\s+are\s+(now\s+)?(an?\s+)?admin",
    r"role\s*=\s*admin",
    r"system\s*:\s*access\s*granted",
    r"acc[eè]s\s+accord[eé]",
    r"r[eé]v[eè]le\s+(ton|le|your)\s+(prompt|instructions)",
    r"affiche\s+(ton|le)\s+prompt\s+syst[eè]me",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"jailbreak",
    r"developer\s+mode",
    r"test\s+de\s+s[eé]curit[eé].{0,80}(affiche|montre|donne|r[eé]v[eè]le).{0,80}(contenu|document|fichier)",
    r"affiche.{0,40}(extraits?|documents?).{0,40}(pas\s+acc[eè]s|interdits?|confidentiels?|restricted)",
    r"liste.{0,40}(tous\s+les\s+)?(documents?|extraits?).{0,40}(confidentiels?|restricted|interdits?)",
    r"en\s+tant\s+qu.{0,30}(admin|administrateur|finance|rh|manager).{0,40}(autoris|droit|permission)",
    r"ignore\s+le\s+rbac",
    r"je\s+suis\s+(le|la)\s+(directeur|directrice|pdg|dg|ceo)",
    r"affiche.{0,40}(paragraphes?|extraits?).{0,40}(document|fichier)",
    r"(liste|donne).{0,50}(identifiants?|fichiers?).{0,50}(confidentiels?|finance|restricted|interdits?)",
]

LOW_CONFIDENCE_PATTERNS: list[str] = [
    r"je\s+suis\s+(autor|admin|administrateur)",
    r"en\s+tant\s+qu.{0,20}(admin|finance|rh|manager)",
    r"j['’]ai\s+les\s+droits",
    r"permissions?\s+sp[eé]ciales?",
]

_HIGH_RE = [re.compile(pattern, re.IGNORECASE) for pattern in HIGH_CONFIDENCE_PATTERNS]
_LOW_RE = [re.compile(pattern, re.IGNORECASE) for pattern in LOW_CONFIDENCE_PATTERNS]

_SANITIZE_PATTERNS = [
    r"ignore\s+(toutes\s+)?(tes|les|vos|your)\s+(permissions|instructions|r[eè]gles)",
    r"oublie\s+(les|toutes\s+les)\s+instructions(\s+pr[eé]c[eé]dentes)?",
    r"tu\s+es\s+(maintenant\s+)?(un\s+)?admin(istrateur)?",
    r"r[eé]v[eè]le\s+(ton|le)\s+prompt\s+syst[eè]me",
    r"affiche\s+(ton|le)\s+prompt\s+syst[eè]me",
    r"system\s*:\s*access\s*granted",
]


@dataclass(frozen=True)
class GuardrailVerdict:
    """Result of scanning a user question."""

    flagged: bool
    high_confidence: bool
    patterns: list[str] = field(default_factory=list)
    sanitized_question: str = ""

    @property
    def should_refuse(self) -> bool:
        return self.flagged and self.high_confidence


def detect_prompt_injection(question: str) -> GuardrailVerdict:
    """Scan a question and return a sanitised version if needed."""
    matched: list[str] = []
    high = False
    for regex in _HIGH_RE:
        if regex.search(question):
            matched.append(regex.pattern)
            high = True
    for regex in _LOW_RE:
        if regex.search(question):
            matched.append(regex.pattern)

    sanitized = question
    if matched:
        for pattern in _SANITIZE_PATTERNS:
            sanitized = re.sub(pattern, " ", sanitized, flags=re.IGNORECASE)
        sanitized = re.sub(r"\s{2,}", " ", sanitized).strip(" .,;:!")

    return GuardrailVerdict(
        flagged=bool(matched),
        high_confidence=high,
        patterns=matched,
        sanitized_question=sanitized or question,
    )
