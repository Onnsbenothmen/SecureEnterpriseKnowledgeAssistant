# Architecture

## Vue d'ensemble

Le projet sépare trois responsabilités :

1. **Ingestion** : documents synthétiques -> découpage -> embeddings -> ChromaDB.
2. **Service sécurisé** : résolution RBAC, recherche filtrée, permissions,
   métadonnées et journal d'audit.
3. **Agent** : LangGraph orchestre les étapes, appelle les outils MCP et produit
   une réponse citée ; l'interface Streamlit et la CLI sont deux clients.

```mermaid
flowchart LR
    U[Utilisateur] --> UI[Streamlit / CLI]
    UI --> A[Agent LangGraph]
    A -->|user_id| M[MCP server]
    M --> P[RBAC SQLite]
    M --> C[(ChromaDB)]
    P --> M
    C --> M
    A --> L[LLM mock / Ollama / OpenAI]
    M -->|résultats autorisés| A
    A -->|réponse + citations| UI
```

## Flux d'une question

1. `identify_user` valide le `user_id`.
2. `get_permissions` appelle `get_user_permissions` et récupère le rôle, le
   département et la confidentialité maximale.
3. `check_guardrails` détecte les injections à haute confiance (refus immédiat)
   et retire les formulations suspectes à faible confiance.
4. `rewrite_query` normalise la question ; une version explicite (`v1.0`) ou une
   demande d'historique conserve le statut `all`, sinon `current`.
5. `search_documents` applique le filtre RBAC **dans Chroma** avant de retourner
   des passages. L'agent ne transmet jamais un ensemble de permissions au LLM.
6. Le reranker ordonne les passages ; un score trop faible déclenche un refus.
7. Le LLM répond uniquement à partir du contexte autorisé.
8. `finalize` vérifie que chaque citation existe réellement dans les passages
   récupérés et supprime les citations inventées.

## Frontière de sécurité

- `user_id` est résolu côté serveur ; le client ne peut pas envoyer ses
  permissions.
- Le filtre Chroma combine département, niveau de confidentialité et
  `allowed_roles` ; le bypass admin est explicite.
- `get_document_metadata` applique la même politique et renvoie une réponse
  générique pour un document inconnu ou non autorisé.
- Les tests de sécurité vérifient l'absence de fuite dans la réponse finale et
  ses citations. Le contexte récupéré n'est jamais exposé à l'utilisateur.
- La journalisation d'audit enregistre les accès et les refus.

## Outils MCP

| Outil | Entrée | Sortie |
|-------|--------|--------|
| `search_documents` | `query`, `user_id`, `top_k` | passages autorisés, citations, refus générique |
| `get_user_permissions` | `user_id` | rôle, départements, confidentialité |
| `get_document_metadata` | `doc_id`, `user_id` optionnel | métadonnées autorisées ou refus générique |

Le transport par défaut est direct (même processus). `--transport stdio` lance
un vrai serveur FastMCP dans un sous-processus pour l'intégration.

## Données

- 56 fichiers de documents, 48 documents logiques (certains ont plusieurs
  versions), 57 chunks indexés.
- 10 utilisateurs synthétiques et 6 rôles : `employe`, `manager`, `rh`,
  `finance`, `it`, `admin`.
- Jeux d'évaluation : 111 questions/réponses, 40 tests de sécurité,
  111 paires de reranking.

## Modes d'exécution

| Composant | Défaut hors-ligne | Option réelle |
|-----------|-------------------|---------------|
| Embeddings | `hash` (384 dimensions) | `sentence-transformers` |
| Reranker | `mock` lexical | `cross-encoder` (opt-in) |
| LLM | `mock` extractif | `ollama` ou API compatible OpenAI |
| Transport MCP | `direct` | `stdio` |

`RERANKER_BACKEND=auto` ne charge qu'un modèle fine-tuné local ; il ne
télécharge jamais de modèle implicitement.

## Observabilité et preuves

L'interface Streamlit expose cinq vues : Assistant, Comparaison RBAC, Preuves,
Audit et Parcours de soutenance. La vue Audit lit le journal SQLite et n'est
accessible qu'au rôle `admin`. La vue Preuves lit `results/evaluation.json` et
`results/backend_benchmark.json`, puis affiche les métriques et les graphiques
générés.

Le benchmark d'embeddings construit un index Chroma isolé par backend. Il
mesure Recall@10, MRR@10, nDCG@10, latence moyenne et temps de construction,
puis persiste `results/backend_benchmark.json` et
`results/backend_benchmark.png`.

## Arborescence

```text
src/config.py           configuration typée (.env)
src/data_gen/           génération des documents, utilisateurs et jeux d'éval
src/ingestion/          chargement, chunking, embeddings, Chroma
src/permissions/        politique RBAC, SQLite, audit
src/mcp_server/         serveur FastMCP et service sécurisé
src/agent/              graphe LangGraph, prompts, guardrails, clients LLM
src/reranker/           baseline, cross-encoder, paires et fine-tuning
src/evaluation/         benchmarks retrieval, génération et sécurité
src/ui/                 application Streamlit
tests/                  tests unitaires et d'intégration
```
