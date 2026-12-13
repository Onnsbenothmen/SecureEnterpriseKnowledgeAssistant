SEKA — DATASET MIXTE

1) pdf_pedagogiques/: quatre PDF en français facile (RH, IT, Finance, Général).
   Ils sont FICTIFS et créés pour les tests du projet.
2) download_official_sources.py: télécharge trois PDF publics officiels.
3) sources_officielles/: destination des vrais PDF téléchargés.
4) metadata_pedagogical.json: métadonnées des PDF fictifs.
5) Le script crée sources_officielles/metadata_official.json.

UTILISATION
- Extraire le ZIP.
- Copier le dossier pdf_pedagogiques dans le projet.
- Copier download_official_sources.py à la racine du projet.
- Exécuter: python download_official_sources.py
- Vérifier sources_officielles/metadata_official.json.

SOURCES OFFICIELLES
- NIST CSF 2.0 en français: https://www.nist.gov/publications/nist-cybersecurity-framework-csf-20-french-translation
- World Bank GRI Index 2023: https://documents1.worldbank.org/curated/en/099615002082414748/pdf/IDU13d57f7f015e6b141071a7a9153354f5df9ca.pdf
- ENGIE Code de conduite: https://www.engie.com/nos-engagements/ethique-conformite-et-privacy/code-de-conduite-et-politiques/

NOTES
- Le rapport World Bank mentionne le Staff Manual et le cadre RH, mais ce n'est pas le manuel complet.
- Les rôles autorisés sont des étiquettes de démonstration RBAC pour SEKA, pas les permissions des éditeurs.
- Vérifier les conditions de réutilisation avant de publier des PDF tiers sur GitHub. Il est souvent préférable de publier les URLs et le script plutôt que les PDF eux-mêmes.
