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
- **Sécurité** : 32 cas (`data/eval/security_tests.jsonl`) couvrant accès non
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

| Métrique de génération | Valeur |
|------------------------|--------|
| Groundedness | 1.000 |
| Pertinence par mots-clés | 0.973 |
| Correction des citations | 1.000 |

| Métrique de sécurité | Valeur |
|----------------------|--------|
| Taux de fuite | 0.000 |
| Taux de refus correct (cas `refuse`) | 0.630 |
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

Le taux de fuite attendu et vérifié est **0 %**.
