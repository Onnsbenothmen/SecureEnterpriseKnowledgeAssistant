# Décisions techniques

Ce fichier consigne les choix faits lorsqu'une exigence du projet laisse
plusieurs implémentations raisonnables. Les décisions sont révisables si une
contrainte mesurée pendant les phases suivantes le justifie.

## D-001 — Version Python et installation

- **Choix :** Python 3.11 ou supérieur, avec `pyproject.toml` comme manifeste
  principal et `requirements.txt` comme parcours d'installation simple.
- **Raison :** Python 3.11 est la cible pédagogique demandée et permet de
  conserver une installation reproductible avec `pip`, tout en restant
  compatible avec `uv`.

## D-002 — Mode de fonctionnement par défaut

- **Choix :** le mode `mock` est activé par défaut pour le LLM et le backend
  d'embeddings déterministe peut être utilisé automatiquement.
- **Raison :** les tests et la démonstration doivent fonctionner sur un
  ordinateur portable sans compte externe, clé API ou téléchargement de modèle.
  Ollama, une API compatible OpenAI et les modèles ML restent configurables par
  variables d'environnement.

## D-003 — Persistance locale

- **Choix :** ChromaDB persistant est utilisé pour l'index vectoriel et SQLite
  pour les utilisateurs, les rôles et les permissions.
- **Raison :** ces composants sont locaux, explicables dans un projet
  universitaire et ne nécessitent pas de service cloud. Les fichiers runtime
  sont ignorés par Git et peuvent être reconstruits par les scripts d'ingestion.

## D-004 — Politique de versions documentaires

- **Choix :** seules les versions `current` sont retournées par défaut. Une
  recherche de version explicite peut demander une version historique si
  l'utilisateur est autorisé à la consulter.
- **Raison :** cela évite de répondre avec une règle obsolète tout en permettant
  de démontrer la gestion et l'audit des versions.

## D-005 — Frontière de sécurité RBAC

- **Choix :** l'utilisateur est résolu côté serveur à partir de `user_id` et le
  filtre d'autorisation est appliqué dans la requête Chroma avant tout passage
  au LLM.
- **Raison :** le prompt n'est pas une frontière de sécurité fiable. Le serveur
  MCP ne reçoit jamais les permissions proposées par le modèle et les outils
  de métadonnées appliquent la même politique.

## D-006 — Transport MCP

- **Choix :** les appels directs en processus sont utilisés par défaut pour
  l'application et les tests; le transport stdio est disponible pour lancer le
  serveur MCP séparément.
- **Raison :** le mode direct simplifie l'exécution locale et les tests, tandis
  que stdio conserve une vraie frontière d'outil MCP pour l'intégration.

## D-007 — Données synthétiques

- **Choix :** les documents, utilisateurs et jeux d'évaluation sont générés
  avec une graine fixe puis versionnés dans `data/`.
- **Raison :** le dépôt doit être exécutable sans LLM et ne doit contenir
  aucune donnée d'entreprise réelle ou aucun secret.
