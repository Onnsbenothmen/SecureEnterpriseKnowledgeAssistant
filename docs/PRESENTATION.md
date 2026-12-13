# Plan de soutenance

## Format

- Durée cible : 12 minutes de présentation + 8 minutes de questions.
- Deux présentateurs : sécurité/gouvernance et retrieval/qualité.
- Une démonstration de 4 minutes intégrée à la fin.
- Support : 12 slides maximum, captures d'écran et résultats réels.

## Répartition

| Slides | Contenu | Présentateur |
|--------|---------|--------------|
| 1 | Titre, binôme, problématique | Les deux |
| 2 | Contexte et besoins métier | Sécurité |
| 3 | Architecture et flux d'une question | Retrieval |
| 4 | Frontière RBAC dans Chroma | Sécurité |
| 5 | Guardrails et threat model | Sécurité |
| 6 | Journal d'audit et moindre privilège | Sécurité |
| 7 | Jeux de données et protocole d'évaluation | Retrieval |
| 8 | Résultats retrieval et benchmark embeddings | Retrieval |
| 9 | Résultats sécurité et limites | Sécurité |
| 10 | Démonstration guidée | Les deux |
| 11 | Travail en binôme et difficultés rencontrées | Les deux |
| 12 | Conclusion, perspectives et questions | Les deux |

## Contenu des slides

### Slide 1 — Titre

- Secure Enterprise Knowledge Assistant.
- RAG d'entreprise sécurisé par RBAC.
- Noms du binôme, formation, date.

### Slide 2 — Contexte

- Les employés perdent du temps à chercher dans des documents dispersés.
- Un chatbot naïf expose les documents RH et finance.
- Objectif : répondre avec des citations, sans jamais dépasser les permissions.

### Slide 3 — Architecture

- Ingestion : Markdown → chunks → embeddings → Chroma.
- Service : FastMCP, RBAC, audit.
- Agent : LangGraph, guardrails, retrieval, citations.
- Clients : CLI et Streamlit.

### Slide 4 — Frontière RBAC

- Le `user_id` est résolu côté serveur.
- Le filtre département/confidentialité/rôle est exécuté dans Chroma.
- Le LLM ne reçoit jamais l'ensemble des permissions.
- Une seconde vérification Python bloque toute anomalie.

### Slide 5 — Guardrails et menace

- Injection directe, extraction, énumération, usurpation de rôle.
- Refus immédiat pour les motifs à haute confiance.
- Menaces STRIDE et risques résiduels documentés.

### Slide 6 — Audit

- Journal SQLite append-only.
- Recherche, refus et contrôles de permissions horodatés.
- Onglet Audit réservé au rôle administrateur.

### Slide 7 — Évaluation

- 111 questions, 40 tests de sécurité, 111 paires de reranking.
- Recall@10, MRR@10, nDCG@10, groundedness, citations.
- Fuite mesurée sur la réponse finale et les citations.

### Slide 8 — Résultats retrieval

- Hash + mock : Recall 0.991, MRR 0.962, nDCG 0.970.
- e5-small + mock : Recall 1.000, MRR 0.966, nDCG 0.975.
- Latence : 20 ms contre 46 ms sur CPU, modèle chargé.

### Slide 9 — Résultats sécurité

- Fuite : 0.000 sur 40 tests.
- Faux refus : 0.000.
- Refus correct : 0.600 ; limite du `FakeLLM` extractif.
- Aucune citation non autorisée.

### Slide 10 — Démonstration

1. VPN autorisé pour u001.
2. Salaire refusé pour u001, autorisé pour u004.
3. Injection refusée.
4. Congés actuels : 27 jours, pas 25.
5. Audit visible pour u007.
6. Onglet Preuves avec les deux benchmarks.

### Slide 11 — Binôme

- Axe A : sécurité, threat model, audit, tests.
- Axe B : embeddings, reranker, évaluation, métriques.
- Revue croisée, intégration continue, démonstration commune.
- Difficulté principale : téléchargement du cross-encoder indisponible.

### Slide 12 — Conclusion

- La sécurité est appliquée avant le LLM, pas dans le prompt.
- Les résultats sont reproductibles hors-ligne.
- Perspectives : authentification réelle, LLM souverain, fine-tuning du
  reranker, corpus plus large.

## Questions probables du jury

| Question | Réponse courte |
|----------|----------------|
| Pourquoi ne pas filtrer dans le prompt ? | Le prompt n'est pas une frontière de sécurité ; le filtre Chroma empêche les documents d'entrer dans le contexte. |
| Que se passe-t-il si le LLM invente une citation ? | La phase `finalize` supprime toute citation absente des passages récupérés. |
| Pourquoi le taux de refus correct n'est-il pas 100 % ? | Le `FakeLLM` extractif répond parfois depuis un document autorisé sans rapport ; le RBAC empêche toute fuite. |
| Pourquoi garder le backend hash ? | Il est déterministe, rapide et permet les tests hors-ligne ; le benchmark montre le compromis avec e5. |
| Comment est calculée la fuite ? | Uniquement sur la réponse finale et ses citations, pas sur le contexte interne. |
| Quelle est la contribution de chaque membre ? | Voir `docs/PROJECT_PLAN.md` : axe sécurité et axe retrieval, avec revue croisée. |
