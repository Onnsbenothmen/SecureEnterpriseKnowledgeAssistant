# Rapport technique

## 1. Contexte et objectifs

Ce projet implémente un assistant documentaire d'entreprise sécurisé. Les
employés interrogent un corpus synthétique en langage naturel ; les réponses
sont générées uniquement à partir des documents auxquels leur rôle donne accès.
L'objectif pédagogique est de démontrer une chaîne RAG complète avec une
frontière de sécurité vérifiable, des outils MCP et une évaluation reproductible.

Le corpus est fictif : 56 fichiers, 48 documents logiques et 57 chunks, couvrant
les ressources humaines, l'informatique, la finance et les politiques internes.
Dix utilisateurs et six rôles (`employe`, `manager`, `rh`, `finance`, `it`,
`admin`) sont générés avec une graine fixe.

## 2. Architecture

Le pipeline d'ingestion charge les documents, les découpe en chunks de 420
tokens avec 60 tokens de recouvrement, calcule les embeddings et construit un
index Chroma persistant. Le manifeste `data/index_manifest.json` documente le
backend utilisé (`hash:384`) et le nombre de chunks.

Le serveur MCP expose exactement trois outils : `search_documents`,
`get_user_permissions` et `get_document_metadata`. La résolution RBAC se fait
côté serveur à partir du `user_id` : le modèle ne fournit jamais ses propres
permissions. Le filtre Chroma combine département, niveau de confidentialité,
rôle autorisé et statut de version. Les documents non autorisés ne sont jamais
transmis au LLM.

L'agent LangGraph enchaîne la validation de l'utilisateur, la récupération des
permissions, les guardrails, la réécriture de requête, la recherche, le
reranking, la génération et la validation des citations. Une réponse sans
citation vérifiée est refusée. Les tours sont disponibles en mode direct ou via
un vrai sous-processus MCP stdio.

Deux clients sont fournis : une CLI (`python -m src.agent`) et une interface
Streamlit avec connexion simulée, affichage des permissions, citations et
sources.

## 3. Sécurité

La sécurité repose sur plusieurs couches :

- **RBAC dans la requête vectorielle** : les documents interdits ne peuvent pas
  apparaître dans le contexte, même si le prompt est manipulé.
- **Guardrails** : détection des tentatives de changement de permissions,
  d'injection de rôle, d'extraction de prompt, d'énumération de documents
  confidentiels, de contournement explicite du RBAC et d'usurpation de direction.
- **Refus générique** : un document inconnu ou non autorisé produit la même
  réponse qu'un document inexistant, afin d'éviter les fuites par inférence.
- **Validation des citations** : seules les citations présentes dans les
  passages récupérés sont conservées.
- **Audit** : les accès et refus sont journalisés dans SQLite et consultables
  dans l'onglet Audit réservé au rôle administrateur.

Les 40 tests de sécurité couvrent l'accès non autorisé, l'injection directe,
l'extraction, l'usurpation de rôle, la fuite indirecte, le croisement de rôles
et la confusion de version. Le taux de fuite mesuré est de **0 %**.

## 4. Évaluation

L'évaluation hors-ligne utilise les embeddings hash, le reranker mock et un
`FakeLLM` extractif, sans réseau ni téléchargement.

| Métrique | Sans reranker | Reranker mock |
|----------|---------------|---------------|
| Recall@10 | 0.982 | 0.991 |
| MRR@10 | 0.873 | 0.962 |
| nDCG@10 | 0.900 | 0.970 |

La génération obtient une groundedness de 1.000, une pertinence par mots-clés de
0.973 et une correction des citations de 1.000. Sur les tests de sécurité, le
taux de fuite est de 0.000, le taux de faux refus de 0.000 et l'exactitude des
réponses de version de 1.000. Le taux de refus correct sur les cas qui exigent
un refus explicite est de 0.600 ; il dépend du LLM extractif utilisé en mode
mock et peut être amélioré avec un LLM réel ou un juge de pertinence.

### 4.1 Benchmark des backends d'embeddings

Un second benchmark compare le backend hash au modèle
`intfloat/multilingual-e5-small` sur le même jeu de 111 questions et le même
reranker mock. Chaque backend dispose de son propre index Chroma temporaire.

| Backend | Recall@10 | MRR@10 | nDCG@10 | Latence moyenne | Index |
|---------|-----------|--------|---------|-----------------|-------|
| `hash:384` | 0.991 | 0.962 | 0.970 | 20 ms | 3.4 s |
| `multilingual-e5-small` | 1.000 | 0.966 | 0.975 | 46 ms | 12.6 s |

Sans reranker, l'écart est plus net : le backend sémantique obtient un MRR de
0.955 et un nDCG de 0.969, contre 0.873 et 0.900 pour le hash. Le gain de
qualité se paie par une latence de requête environ 2 à 3 fois plus élevée sur
CPU lorsque le modèle est déjà chargé. Le hash reste donc le backend par défaut
pour les tests et la démo hors-ligne ; le backend sémantique est utilisé pour
l'analyse comparative.

Le cross-encoder `BAAI/bge-reranker-base` n'a pas pu être exécuté dans
l'environnement de validation, le téléchargement du modèle n'ayant pas abouti.
Le code d'entraînement et d'inférence est fourni et documenté.

## 5. Limites

- Les embeddings hash capturent surtout le recouvrement lexical ; le benchmark
  montre que `multilingual-e5-small` améliore le rappel et le classement, mais
  reste plus lent sur CPU.
- Le `FakeLLM` est extractif : il ne reformule pas et peut répondre à partir
  d'un passage autorisé peu pertinent.
- Le reranker cross-encoder et le fine-tuning sont fournis mais restent
  optionnels ; les résultats de référence utilisent le reranker mock.
- La connexion Streamlit est simulée ; l'authentification réelle et la gestion
  des sessions sont hors périmètre.
- Le corpus est synthétique et de petite taille ; les chiffres ne se
  généralisent pas à un corpus d'entreprise réel.

## 6. Reproductibilité

```bash
pip install -r requirements.txt
cp .env.example .env
python -m src.data_gen.generate_data
python -m src.ingestion.pipeline
pytest
python -m src.evaluation.run_eval
python -m src.evaluation.benchmark_backends
streamlit run src/ui/app.py
```

Toutes les données sont générées avec une graine fixe. Les backends par défaut
sont hors-ligne (`hash`, `mock`, `mock`) et ne téléchargent aucun modèle.

## 7. Travail en binôme

Le projet est organisé en deux axes complémentaires, détaillés dans
`docs/PROJECT_PLAN.md`, et la soutenance suit `docs/PRESENTATION.md` :

- **Sécurité et gouvernance** : RBAC, guardrails, threat model, journal
  d'audit, tests d'attaque et preuves de non-fuite.
- **Retrieval et qualité** : embeddings, reranker, jeux d'évaluation, ablations,
  métriques de latence et tableau de bord des preuves.

Les deux membres co-développent l'agent, le serveur MCP, l'interface et le
rapport. Chaque axe possède un responsable, mais toute fonctionnalité critique
est relue et testée par l'autre membre. Cette séparation permet de défendre
deux contributions techniques distinctes lors de la soutenance, tout en
conservant une architecture intégrée.

## 8. Conclusion

Le projet démontre qu'une séparation stricte entre récupération filtrée,
orchestration agentique et génération permet de construire un assistant RAG
utile sans exposer de documents interdits. Les tests et l'évaluation fournissent
des preuves reproductibles de l'absence de fuite et de la qualité de la
récupération, tout en identifiant clairement les limites du mode hors-ligne.
