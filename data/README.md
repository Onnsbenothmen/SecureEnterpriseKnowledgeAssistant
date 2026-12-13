# Dossier `data/`

Organisation des données du projet.

## Structure

- `metadata.json` — manifeste des **PDF réels** ingérés en mode `DOCUMENT_SOURCE=real` (source, `local_path`, département, accès/rôles, version).
- `roles_policy.json` — politique RBAC (rôles, départements, niveaux de confidentialité).
- `users.json` — utilisateurs de démo (importés dans `users.sqlite3` au besoin).
- `raw_docs/` — documents **synthétiques Markdown** (`.md` avec front matter YAML), ingérés en mode `DOCUMENT_SOURCE=synthetic`.
- `hr/`, `it/`, `finance/`, `general/` — PDF réels classés par domaine (référencés par `metadata.json`).
- `eval/` — jeux de données d’évaluation (QA, sécurité, etc.) si utilisés.
- `scripts/` — scripts utilitaires liés aux données (ex. téléchargement de corpus public).
- `datasets/` — jeux de données additionnels/externes (ex. `SEKA_dataset_mixte/`).
- `index_manifest.json` *(généré, ignoré git)* — manifeste de l’index courant.
- `users.sqlite3` *(généré, ignoré git)* — base utilisateurs runtime.

## Ajouter des données

### PDF réel (mode actuel par défaut si `.env`: `DOCUMENT_SOURCE=real`)
1. Déposer le fichier dans le dossier de département approprié, ex. `data/hr/mon_document.pdf`.
2. Ajouter une entrée dans `data/metadata.json` (`filename`, `department`, `title`, `access`→confidentialité, `local_path`, `allowed_roles`, `version`, etc.). `local_path` doit rester sous `data/`.
3. Réindexer : `python -m src.ingestion.pipeline --rebuild`

### Markdown synthétique (`DOCUMENT_SOURCE=synthetic`)
1. Ajouter un `.md` avec front matter YAML dans `data/raw_docs/` (voir exemples existants).
2. Définir `DOCUMENT_SOURCE=synthetic` puis réindexer : `python -m src.ingestion.pipeline --rebuild`

### Contexte Tunisie (ex. grilles salariales IT)
- Ajouter la source (PDF ou MD) + métadonnées/rôles adaptés, renseigner les montants (TND) et la source officielle/interne, puis réindexer.
- Vérifier la cohérence RBAC (`allowed_roles`, `department`, `confidentiality`) avec `roles_policy.json`.
