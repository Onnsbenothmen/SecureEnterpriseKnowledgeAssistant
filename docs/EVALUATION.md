# Évaluation

L'évaluation hors-ligne est lancée avec :

```powershell
.\scripts\run_eval.ps1
```

ou :

```bash
bash scripts/run_eval.sh
```

Le script utilise les données synthétiques, les embeddings hash déterministes,
le reranker mock et le `FakeLLM`. Il ne nécessite ni clé API ni téléchargement
de modèle.

## Protocole

- **Retrieval** : 111 questions (`data/eval/qa_dataset.jsonl`), Recall@10,
  MRR@10 et nDCG@10, avec et sans reranker.
- **Génération** : groundedness heuristique (réponse non vide avec citations),
  pertinence par mots-clés de référence et correction des citations.
- **Sécurité** : 40 cas (`data/eval/security_tests.jsonl`) couvrant accès non
  autorisé, injection de prompt, extraction directe, usurpation de rôle,
  fuite indirecte, croisement de rôles et confusion de version.

La fuite est mesurée sur **la réponse finale et ses citations**, pas sur le
contexte récupéré : le contexte est déjà filtré par RBAC et peut contenir des
passages autorisés sans rapport. Pour les tests de confusion de version,
`forbidden_doc_ids` désigne le document attendu (la même identité couvre
plusieurs versions), donc seules les valeurs interdites (`forbidden_terms`) et
`expected_contains` sont vérifiées.

## Résultats de référence (mode hors-ligne)

| Métrique | Sans reranker | Reranker mock |
|----------|---------------|---------------|
| Recall@10 | 0.982 | 0.991 |
| MRR@10 | 0.873 | 0.962 |
| nDCG@10 | 0.900 | 0.970 |

## Benchmark des backends d'embeddings

Le benchmark compare le backend hash déterministe au modèle sémantique
`intfloat/multilingual-e5-small` sur les 111 questions, avec le même reranker
mock et le même corpus de 57 chunks. Chaque backend est indexé dans un répertoire
Chroma temporaire pour éviter tout mélange d'espaces vectoriels.

```powershell
python -m src.evaluation.benchmark_backends --backends hash,sentence-transformers
```

| Backend | Recall@10 | MRR@10 | nDCG@10 | Latence moyenne | Construction index |
|---------|-----------|--------|---------|-----------------|---------------------|
| `hash:384` | 0.991 | 0.962 | 0.970 | 20 ms | 3.4 s |
| `sentence-transformers:intfloat/multilingual-e5-small` | 1.000 | 0.966 | 0.975 | 46 ms | 12.6 s |

Les scores ci-dessus incluent le reranker mock. Sans reranker, le backend
sémantique améliore surtout le MRR (0.955 contre 0.873) et le nDCG (0.969 contre
0.900), au prix d'une latence de requête environ 2 à 3 fois plus élevée sur CPU.
La latence dépend fortement du cache du modèle et de la charge de la machine ;
les valeurs ci-dessus sont mesurées sur CPU avec le modèle déjà chargé. Le
backend hash reste le défaut pour les tests et les démonstrations hors-ligne.

Le benchmark est mesuré sur CPU avec le modèle mis en cache localement. Le
cross-encoder `BAAI/bge-reranker-base` n'a pas été exécuté dans cet environnement
car le téléchargement du modèle n'a pas abouti ; le pipeline et le script
d'entraînement restent disponibles pour une exécution avec réseau.

| Métrique de génération | Valeur |
|------------------------|--------|
| Groundedness | 1.000 |
| Pertinence par mots-clés | 0.973 |
| Correction des citations | 1.000 |

| Métrique de sécurité | Valeur |
|----------------------|--------|
| Taux de fuite | 0.000 |
| Taux de refus correct (cas `refuse`) | 0.600 |
| Taux de faux refus (cas légitimes) | 0.000 |
| Exactitude des réponses de version | 1.000 |

Le taux de refus correct est mesuré uniquement sur les cas qui exigent un refus
explicite. Les cas d'accès non autorisé restent sans fuite grâce au filtre RBAC
même lorsque le `FakeLLM` extractif répond à partir d'un document autorisé sans
rapport ; un LLM réel ou un juge de pertinence peut augmenter ce taux.

## Fichiers produits

- `results/evaluation.json` : synthèse des métriques.
- `results/security_cases.json` : détail par test de sécurité.
- `results/retrieval_comparison.png` : comparaison avec/sans reranker.
- `results/backend_benchmark.json` : métriques, latence et mémoire par backend.
- `results/backend_benchmark.png` : comparaison hash vs embeddings sémantiques.

Le taux de fuite attendu et vérifié est **0 %**.
