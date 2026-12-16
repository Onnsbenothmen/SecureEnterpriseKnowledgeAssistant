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
index Chroma persistant. La recherche est hybride : dense et BM25, fusionnés par
Reciprocal Rank Fusion, puis reranking. Le filtre RBAC s'applique aux deux
recherches, et les statistiques BM25 ne portent que sur les chunks autorisés. Le manifeste `data/index_manifest.json` documente le
backend utilisé (`hash:384`) et le nombre de chunks.

Le serveur MCP expose exactement trois outils : `search_documents`,
`get_user_permissions` et `get_document_metadata`. La résolution RBAC se fait
côté serveur à partir du `user_id` : le modèle ne fournit jamais ses propres
permissions. Le filtre Chroma combine département, niveau de confidentialité,
rôle autorisé et statut de version. Les documents non autorisés ne sont jamais
transmis au LLM.

L'agent LangGraph enchaîne la validation de l'utilisateur, la récupération des
permissions, les guardrails, la réécriture de requête, la recherche, le
reranking, la génération et la validation des citations. Les citations non vérifiées sont
supprimées. Les tours sont disponibles en mode direct ou via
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

### 4.1 Recherche (111 questions)

`python -m src.evaluation.compare_retrieval` — embeddings `hash`, reranker `mock`,
métriques calculées par document.

| Configuration | Recall@5 | MRR | nDCG@5 |
|---|---|---|---|
| Dense | 0,964 | 0,873 | 0,894 |
| Sparse (BM25) | 0,991 | 0,971 | 0,975 |
| Hybride (RRF, k = 60) | 0,991 | 0,948 | 0,958 |
| Dense + reranker | 0,991 | 0,962 | 0,970 |
| Sparse + reranker | 0,991 | 0,966 | 0,971 |
| Hybride + reranker | 0,991 | 0,949 | 0,960 |

L'hybride améliore le MRR par rapport au dense (IC bootstrap à 95 % de la
différence : +0,035 à +0,117, sans reranker). BM25 seul reste le meilleur ici :
les embeddings `hash` ne sont pas sémantiques et les questions reprennent le
vocabulaire des documents. La comparaison est à refaire avec
`multilingual-e5-small`.

### 4.2 Génération et sécurité (mode hors-ligne, `FakeLLM`)

| Métrique | Valeur |
|---|---|
| Groundedness heuristique (présence de citations) | 0,766 |
| Pertinence par mots-clés | 0,784 |
| Taux de fuite | 0,000 |
| Refus corrects | 0,857 |
| Faux refus (2 cas sur 5) | 0,400 |
| Exactitude des réponses de version | 0,750 |

Ces valeurs viennent d'un modèle factice et ne mesurent pas un vrai LLM.

### 4.3 Génération avec un vrai LLM

`python -m src.evaluation.eval_llm --limit 50` avec `LLM_PROVIDER=ollama` et
`JUDGE_PROVIDER=ollama` : faithfulness, answer relevancy et correction jugées par
LLM. Accord du juge avec un humain : `python -m src.evaluation.check_judge`
(kappa de Cohen).

_À compléter avec les résultats mesurés : modèle, faithfulness, answer
relevancy, correction, kappa._

### 4.4 Fine-tuning du reranker

Modèle : `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, 2 époques sur CPU
(environ 11 minutes). Séparation train/test **par document** : 79 questions
d'entraînement, 32 de test. Chaque question est classée parmi 21 passages.

| Jeu de test | Modèle | Recall@1 | Recall@3 | MRR | s/question |
|---|---|---|---|---|---|
| 32 questions d'origine | Base | 1,000 | 1,000 | 1,000 | 3,47 |
| 32 questions d'origine | Fine-tuné | 1,000 | 1,000 | 1,000 | 2,45 |
| 28 questions reformulées | Base | 0,750 | 0,929 | 0,838 | 3,42 |
| 28 questions reformulées | Fine-tuné | 0,607 | 0,786 | 0,703 | 3,14 |

Les questions d'origine saturent à 1,0 et ne permettent pas de comparer. Un
second jeu (`data/eval/hard_questions.jsonl`, `python -m src.reranker.evaluate_hard`)
reformule les questions sur les mêmes documents de test, en évitant leur
vocabulaire. Il a été rédigé avec l'aide d'un assistant IA, après le premier
résultat et avant toute mesure sur ces questions.

**Le fine-tuning dégrade le modèle** (Recall@1 : 21 bonnes réponses sur 28 avant,
17 sur 28 après). Causes probables, non vérifiées : peu de données
d'entraînement (79 questions), exemples négatifs peu variés et surapprentissage
(perte d'entraînement de 0,017). Nous conservons donc le modèle de base. Le jeu
de test est petit : les écarts sont à interpréter avec prudence.

Pistes : davantage de questions reformulées à l'entraînement, négatifs plus
difficiles, jeu de validation et taux d'apprentissage plus faible.

## 5. Limites

- Les embeddings hash capturent surtout le recouvrement lexical ; le benchmark
  montre que `multilingual-e5-small` améliore le rappel et le classement, mais
  reste plus lent sur CPU.
- Le `FakeLLM` est extractif : il ne reformule pas et peut répondre à partir
  d'un passage autorisé peu pertinent.
- Le fine-tuning du reranker n'apporte pas de gain (section 4.4) ; les résultats
  de recherche de la section 4.1 utilisent le reranker mock.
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
