# Plan de projet en binôme

## 1. Objectif du binôme

Livrer un assistant RAG d'entreprise sécurisé, démontrable et évalué, avec deux
contributions techniques distinctes mais intégrées :

- **Axe A — Sécurité et gouvernance** : RBAC, guardrails, threat model, audit,
  tests d'attaque et preuves de non-fuite.
- **Axe B — Retrieval et qualité** : embeddings, reranker, jeu d'évaluation,
  ablations, métriques et observabilité des performances.

Le tronc commun (agent LangGraph, MCP, UI Streamlit, rapport, démonstration) est
co-développé et revu par les deux membres.

## 2. Répartition des rôles

| Domaine | Membre A | Membre B | Livrables partagés |
|---------|----------|----------|--------------------|
| RBAC et permissions | Responsable | Relecture | Politique, tests, documentation |
| Guardrails et threat model | Responsable | Relecture | Menaces, scénarios, tests |
| Audit et conformité | Responsable | UI audit | Journal SQLite, écran Audit |
| Embeddings et index | Relecture | Responsable | Benchmark hash vs e5 |
| Reranker et fine-tuning | Relecture | Responsable | Ablation, modèle optionnel |
| Évaluation | Coréférent | Responsable | Jeux de données, métriques |
| UI Streamlit | Co-développement | Co-développement | Assistant, preuves, audit |
| Rapport et soutenance | Co-rédaction | Co-rédaction | Rapport, slides, démo |

Chaque membre est responsable d'un axe, mais aucune fonctionnalité n'est
considérée terminée sans relecture et test par l'autre membre.

## 3. Jalons

| Jalon | Contenu | Critère d'acceptation |
|-------|---------|-----------------------|
| M0 — Cadrage | Périmètre, données synthétiques, rôles, architecture | Architecture validée, 10 utilisateurs et 6 rôles générés |
| M1 — Socle sécurisé | Ingestion, Chroma, RBAC, MCP, agent minimal | Une recherche ne retourne que des documents autorisés |
| M2 — Agent complet | Guardrails, rewriting, citations, refus, CLI | Tests d'injection et de fuite au vert |
| M3 — Qualité retrieval | Reranker, jeux d'évaluation, premières métriques | Recall@10 et nDCG@10 mesurés avec et sans reranker |
| M4 — Interface et preuves | Streamlit, comparaison RBAC, écran Audit, benchmark | Démo reproductible sans réseau |
| M5 — Livraison | Rapport, slides, scénario de soutenance, CI | Suite de tests verte, résultats persistés, démo chronométrée |

## 4. Deux workstreams parallèles

### Axe A — Sécurité et gouvernance

1. Formaliser les actifs, frontières de confiance et menaces dans
   `docs/THREAT_MODEL.md`.
2. Vérifier que le filtre RBAC est bien exécuté dans Chroma et non dans le
   prompt.
3. Étendre les tests : extraction de document, énumération, usurpation de rôle,
   injection indirecte, confusion de version.
4. Ajouter l'écran Audit réservé au rôle administrateur.
5. Produire un tableau menaces → mitigations → tests → résultats.

### Axe B — Retrieval et qualité

1. Comparer hash et `multilingual-e5-small` sur le même jeu de 111 questions.
2. Mesurer Recall@10, MRR@10, nDCG@10, latence et temps de construction.
3. Exécuter l'ablation avec et sans reranker mock.
4. Documenter la procédure de fine-tuning du cross-encoder et ses limites.
5. Exposer les résultats dans l'onglet Preuves de l'interface.

## 5. Définition de terminé

Une tâche est terminée lorsque :

- le code est relu par l'autre membre ;
- un test automatisé couvre le comportement critique ;
- la documentation ou le rapport est mis à jour ;
- la démonstration fonctionne en mode hors-ligne ;
- aucune régression n'est introduite dans la suite `pytest`.

## 6. Calendrier indicatif

| Semaine | Axe A — Sécurité | Axe B — Retrieval | Intégration |
|---------|------------------|-------------------|-------------|
| 1 | Périmètre, rôles, politique RBAC | Corpus, chunking, embeddings | Architecture |
| 2 | Filtre Chroma, refus générique | Index et recherche baseline | Agent minimal |
| 3 | Guardrails, tests d'injection | Jeu de 111 questions | MCP et CLI |
| 4 | Audit SQLite, threat model | Reranker mock, premières métriques | Interface Streamlit |
| 5 | 40 tests sécurité, revue croisée | Benchmark hash vs e5 | Comparaison RBAC |
| 6 | Écran Audit, preuves de non-fuite | Ablations et graphiques | Onglet Preuves |
| 7 | Rapport sécurité, limites | Rapport retrieval, limites | Répétition de la démo |
| 8 | Questions jury, corrections | Optimisation, captures | Soutenance |

Le calendrier est indicatif : les jalons M0 à M5 restent les critères de
validation, indépendamment du nombre de semaines disponibles.

## 7. Risques et parades

| Risque | Impact | Parade |
|--------|--------|--------|
| Modèle sémantique trop lent sur CPU | Démo dégradée | Garder hash par défaut, e5 en benchmark |
| Téléchargement de modèle indisponible | Cross-encoder non exécuté | Documenter la limite, fournir le script |
| Fuite par citation ou métadonnée | Critique | Filtrer dans Chroma, tester la réponse finale |
| Confusion entre versions | Réponse obsolète | Statut `current` par défaut, tests dédiés |
| Manque de temps pour le rapport | Livrable incomplet | Rédaction continue, jalons M4/M5 |
| Travail en silo | Intégration tardive | Revue croisée et démo hebdomadaire |

## 8. Commandes de vérification

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m src.evaluation.run_eval
.\.venv\Scripts\python.exe -m src.evaluation.benchmark_backends
.\.venv\Scripts\streamlit.exe run src/ui/app.py
```
