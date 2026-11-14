"""Finance department documents (12 logical documents)."""

from __future__ import annotations

from src.data_gen.catalog_common import Document, doc, faq, sec, single, version

_DEPT = "finance"
_OWNER = "Direction Financière"

FINANCE_DOCUMENTS: list[Document] = [
    # ------------------------------------------------------------------ 1. budget
    doc(
        doc_id="fin-budget-2026",
        title="Budget annuel 2026",
        department=_DEPT,
        owner=_OWNER,
        tags=["budget", "2026", "dépenses", "confidentiel"],
        versions=[
            version(
                version="1.0",
                status="superseded",
                date="2025-11-15",
                confidentiality="restricted",
                summary="Projet de budget 2026 (4,2 M€) remplacé par la version votée.",
                sections=[
                    sec(
                        "Enveloppe globale",
                        "Le projet de budget 2026 prévoyait une enveloppe totale de 4,2 millions d'euros, dont 1,1 million pour l'IT "
                        "et 800 000 euros pour le marketing.",
                    )
                ],
                faqs=[
                    faq(
                        "Quel était le montant du projet de budget 2026 ?",
                        "Le projet de budget 2026 s'élevait à 4,2 millions d'euros.",
                    )
                ],
                secret_terms=["4,2 millions", "4.2", "1,1 million"],
            ),
            version(
                version="2.0",
                status="current",
                date="2026-01-12",
                confidentiality="restricted",
                summary="Budget 2026 voté : 4,8 M€ au total.",
                sections=[
                    sec(
                        "Enveloppe globale",
                        "Le budget 2026 voté s'élève à 4,8 millions d'euros. Il se répartit en 1,35 million pour l'IT, "
                        "900 000 euros pour le marketing, 700 000 euros pour les RH et 1,85 million pour les opérations.",
                    ),
                    sec(
                        "Suivi budgétaire",
                        "Un comité budgétaire mensuel compare les dépenses réalisées au budget. Tout dépassement supérieur à 5 pour cent "
                        "d'une ligne doit être justifié par le directeur de département et validé par la direction financière.",
                    ),
                ],
                faqs=[
                    faq(
                        "Quel est le budget total de l'entreprise pour 2026 ?",
                        "Le budget 2026 voté s'élève à 4,8 millions d'euros.",
                    ),
                    faq(
                        "Quel est le budget alloué à l'IT en 2026 ?",
                        "Le budget IT 2026 est de 1,35 million d'euros.",
                    ),
                ],
                secret_terms=["4,8 millions", "4.8", "1,35 million", "900 000", "700 000"],
            ),
        ],
    ),
    # ------------------------------------------------------------ 2. notes de frais
    single(
        doc_id="fin-notes-frais",
        title="Politique de notes de frais",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2026-01-01",
        tags=["notes de frais", "dépenses", "remboursement", "déplacement"],
        summary="Plafonds de remboursement et procédure de soumission.",
        sections=[
            sec(
                "Plafonds",
                "Les repas sont remboursés jusqu'à 25 euros par repas. L'hôtel est plafonné à 150 euros par nuit en province et "
                "200 euros par nuit à Paris. Le remboursement kilométrique est de 0,45 euro par kilomètre.",
            ),
            sec(
                "Soumission",
                "Les justificatifs doivent être soumis dans les 30 jours suivant la dépense via l'outil de notes de frais. "
                "Toute dépense supérieure à 500 euros nécessite l'accord préalable du manager.",
            ),
        ],
        faqs=[
            faq(
                "Quel est le plafond de remboursement d'un hôtel à Paris ?",
                "Le plafond est de 200 euros par nuit à Paris et de 150 euros en province.",
            ),
            faq(
                "Dans quel délai soumettre une note de frais ?",
                "Les justificatifs doivent être soumis dans les 30 jours suivant la dépense.",
            ),
        ],
    ),
    # -------------------------------------------------------------------- 3. paie
    doc(
        doc_id="fin-paie",
        title="Calendrier de paie",
        department=_DEPT,
        owner=_OWNER,
        tags=["paie", "salaire", "calendrier", "confidentiel"],
        versions=[
            version(
                version="1.0",
                status="superseded",
                date="2024-01-01",
                confidentiality="confidential",
                summary="Ancien calendrier : paiement le 27 et clôture le 15.",
                sections=[
                    sec(
                        "Calendrier",
                        "Les salaires étaient versés le 27 de chaque mois. La clôture des variables de paie intervenait le 15 du mois.",
                    )
                ],
                faqs=[
                    faq(
                        "À quelle date les salaires étaient-ils versés auparavant ?",
                        "Les salaires étaient versés le 27 de chaque mois.",
                    )
                ],
            ),
            version(
                version="2.0",
                status="current",
                date="2026-01-01",
                confidentiality="confidential",
                summary="Calendrier actuel : paiement le 26 et clôture le 18.",
                sections=[
                    sec(
                        "Calendrier",
                        "Les salaires sont versés le 26 de chaque mois. Si le 26 tombe un jour non ouvré, le versement est avancé au "
                        "dernier jour ouvré précédent.",
                        "La clôture des variables de paie (heures supplémentaires, primes, absences) intervient le 18 du mois.",
                    ),
                    sec(
                        "Primes",
                        "Le bonus annuel est versé avec la paie de mars. Les régularisations sont possibles jusqu'au 30 avril.",
                    ),
                ],
                faqs=[
                    faq(
                        "À quelle date les salaires sont-ils versés ?",
                        "Les salaires sont versés le 26 de chaque mois.",
                    ),
                    faq(
                        "Quand est versé le bonus annuel ?",
                        "Le bonus annuel est versé avec la paie de mars.",
                    ),
                    faq(
                        "Quand clôturent les variables de paie ?",
                        "Les variables de paie sont clôturées le 18 du mois.",
                    ),
                ],
            ),
        ],
    ),
    # ------------------------------------------------------------------ 4. achats
    single(
        doc_id="fin-achats",
        title="Procédure d'achats",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-10-10",
        tags=["achats", "commande", "devis", "fournisseur"],
        summary="Seuils de validation et règles de mise en concurrence.",
        sections=[
            sec(
                "Seuils",
                "Tout achat supérieur à 500 euros doit faire l'objet d'un bon de commande. Entre 10 000 et 50 000 euros, trois devis "
                "sont obligatoires. Au-delà de 50 000 euros, un appel d'offres formalisé est requis.",
            ),
            sec(
                "Validation",
                "Le bon de commande est validé par le manager puis par la direction financière. Aucune facture ne peut être payée "
                "sans bon de commande associé.",
            ),
        ],
        faqs=[
            faq(
                "À partir de quel montant un bon de commande est-il obligatoire ?",
                "Un bon de commande est obligatoire pour tout achat supérieur à 500 euros.",
            ),
            faq(
                "Combien de devis sont nécessaires entre 10 000 et 50 000 euros ?",
                "Trois devis sont obligatoires entre 10 000 et 50 000 euros.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 5. fournisseurs
    single(
        doc_id="fin-fournisseurs",
        title="Référentiel fournisseurs",
        department=_DEPT,
        confidentiality="confidential",
        owner=_OWNER,
        date="2025-08-15",
        tags=["fournisseurs", "due diligence", "paiement", "achats"],
        summary="Critères de référencement et conditions de paiement fournisseurs.",
        sections=[
            sec(
                "Référencement",
                "Tout nouveau fournisseur doit faire l'objet d'une vérification d'identité, d'une vérification bancaire et d'une "
                "due diligence anti-corruption. Le référencement est validé par la direction financière.",
            ),
            sec(
                "Paiement",
                "Les fournisseurs sont payés à 30 jours fin de mois, sauf accord dérogatoire. Les factures supérieures à 10 000 euros "
                "requièrent une double validation.",
            ),
        ],
        faqs=[
            faq(
                "Quel est le délai de paiement standard des fournisseurs ?",
                "Les fournisseurs sont payés à 30 jours fin de mois.",
            ),
            faq(
                "Quelles vérifications pour référencer un fournisseur ?",
                "Une vérification d'identité, une vérification bancaire et une due diligence anti-corruption sont requises.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 6. facturation
    single(
        doc_id="fin-facturation",
        title="Facturation clients",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-07-01",
        tags=["facturation", "client", "paiement", "comptabilité"],
        summary="Règles d'émission des factures et relances.",
        sections=[
            sec(
                "Émission",
                "Chaque facture porte un numéro séquentiel unique. Les factures sont émises le dernier jour ouvré du mois et envoyées "
                "au client sous 48 heures.",
            ),
            sec(
                "Paiement et relances",
                "Le délai de paiement standard est de 30 jours. Une relance est envoyée à J+5 après l'échéance, puis une mise en demeure "
                "à J+30. Des pénalités de retard de 10 pour cent par an s'appliquent.",
            ),
        ],
        faqs=[
            faq(
                "Quel est le délai de paiement standard des clients ?",
                "Le délai de paiement standard est de 30 jours.",
            ),
            faq(
                "Quelles pénalités de retard applique-t-on ?",
                "Des pénalités de retard de 10 pour cent par an s'appliquent après l'échéance.",
            ),
        ],
    ),
    # -------------------------------------------------------------------- 7. TVA
    single(
        doc_id="fin-tva",
        title="TVA et déclarations fiscales",
        department=_DEPT,
        confidentiality="confidential",
        owner=_OWNER,
        date="2025-06-15",
        tags=["TVA", "fiscalité", "déclaration", "comptabilité"],
        summary="Taux de TVA, déclarations mensuelles et ventes intracommunautaires.",
        sections=[
            sec(
                "Taux et déclarations",
                "Le taux de TVA appliqué aux prestations est de 20 pour cent. Une déclaration de TVA est déposée chaque mois avant "
                "le 15 du mois suivant.",
            ),
            sec(
                "Ventes intracommunautaires",
                "Les ventes intracommunautaires sont déclarées via le guichet unique OSS. Les numéros de TVA des clients européens "
                "sont vérifiés avant facturation.",
            ),
        ],
        faqs=[
            faq(
                "Quel taux de TVA applique l'entreprise sur ses prestations ?",
                "Le taux de TVA appliqué est de 20 pour cent.",
            ),
            faq(
                "Quand dépose-t-on la déclaration de TVA ?",
                "La déclaration de TVA est déposée chaque mois avant le 15 du mois suivant.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 8. budget IT
    single(
        doc_id="fin-budget-it",
        title="Budget IT détaillé 2026",
        department=_DEPT,
        confidentiality="restricted",
        owner=_OWNER,
        date="2026-01-20",
        tags=["budget", "IT", "cloud", "licences", "confidentiel"],
        summary="Répartition détaillée du budget IT 2026.",
        sections=[
            sec(
                "Répartition",
                "Le budget IT 2026 s'élève à 1,35 million d'euros. Il se décompose en 420 000 euros de cloud, 300 000 euros de matériel, "
                "350 000 euros de licences logicielles et 280 000 euros de cybersécurité.",
            ),
            sec(
                "Engagements",
                "Le contrat cloud principal représente un engagement de 3 ans. Les renégociations de licences sont prévues au "
                "quatrième trimestre 2026.",
            ),
        ],
        faqs=[
            faq(
                "Quelle part du budget IT est consacrée au cloud ?",
                "Le budget cloud 2026 est de 420 000 euros.",
            ),
            faq(
                "Quel est le montant du budget cybersécurité 2026 ?",
                "Le budget cybersécurité 2026 est de 280 000 euros.",
            ),
        ],
        secret_terms=["420 000", "300 000", "350 000", "280 000", "1,35 million"],
    ),
    # --------------------------------------------------------------- 9. audit
    single(
        doc_id="fin-audit",
        title="Audit financier annuel",
        department=_DEPT,
        confidentiality="restricted",
        owner=_OWNER,
        date="2025-12-20",
        tags=["audit", "contrôle", "réserves", "confidentiel"],
        summary="Périmètre de l'audit externe et suivi des recommandations.",
        sections=[
            sec(
                "Périmètre",
                "L'audit externe couvre les comptes annuels et les procédures de contrôle interne. Le cabinet mandaté est présent "
                "sur site pendant 3 semaines en février.",
            ),
            sec(
                "Constats",
                "L'audit 2025 a formulé 7 recommandations, dont 2 réserves mineures sur le rapprochement bancaire. Le plan d'action "
                "doit être finalisé avant le 30 juin 2026.",
            ),
        ],
        faqs=[
            faq(
                "Combien de recommandations l'audit 2025 a-t-il formulées ?",
                "L'audit 2025 a formulé 7 recommandations, dont 2 réserves mineures.",
            ),
            faq(
                "Quand l'audit externe est-il sur site ?",
                "Le cabinet d'audit est présent sur site pendant 3 semaines en février.",
            ),
        ],
        secret_terms=["7 recommandations", "2 réserves", "30 juin 2026"],
    ),
    # ------------------------------------------------------------ 10. subventions
    single(
        doc_id="fin-subventions",
        title="Subventions et crédit d'impôt recherche",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-09-01",
        tags=["subventions", "CIR", "recherche", "financement"],
        summary="Crédit d'impôt recherche et suivi des aides publiques.",
        sections=[
            sec(
                "Crédit d'impôt recherche",
                "Les dépenses de R&D éligibles au CIR sont déclarées au printemps. Le taux du CIR est de 30 pour cent jusqu'à "
                "100 millions d'euros de dépenses éligibles.",
            ),
            sec(
                "Suivi",
                "Un tableau de suivi recense les subventions obtenues et leurs conditions d'utilisation. Toute subvention supérieure "
                "à 50 000 euros fait l'objet d'un audit interne annuel.",
            ),
        ],
        faqs=[
            faq(
                "Quel est le taux du crédit d'impôt recherche ?",
                "Le taux du CIR est de 30 pour cent jusqu'à 100 millions d'euros de dépenses éligibles.",
            ),
            faq(
                "Quand déclare-t-on les dépenses de R&D au CIR ?",
                "Les dépenses éligibles au CIR sont déclarées au printemps.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 11. trésorerie
    single(
        doc_id="fin-tresorerie",
        title="Trésorerie et lignes de crédit",
        department=_DEPT,
        confidentiality="restricted",
        owner=_OWNER,
        date="2026-02-15",
        tags=["trésorerie", "cash", "crédit", "banque", "confidentiel"],
        summary="Position de trésorerie et lignes bancaires disponibles.",
        sections=[
            sec(
                "Position",
                "La trésorerie disponible s'élève à 2,1 millions d'euros au 1er février 2026. Une ligne de crédit revolving de "
                "1 million d'euros est disponible pour les besoins de court terme.",
            ),
            sec(
                "Règles de gestion",
                "Le seuil d'alerte de trésorerie est fixé à 800 000 euros. En dessous de ce seuil, le comité financier est réuni "
                "sous 48 heures. Les placements sont limités aux supports sans risque.",
            ),
        ],
        faqs=[
            faq(
                "Quelle est la trésorerie disponible début 2026 ?",
                "La trésorerie disponible s'élève à 2,1 millions d'euros au 1er février 2026.",
            ),
            faq(
                "Quel est le seuil d'alerte de trésorerie ?",
                "Le seuil d'alerte de trésorerie est de 800 000 euros.",
            ),
        ],
        secret_terms=["2,1 millions", "2.1", "1 million", "800 000"],
    ),
    # ----------------------------------------------------------- 12. déplacements
    single(
        doc_id="fin-deplacements",
        title="Déplacements professionnels",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-05-20",
        tags=["déplacement", "train", "avion", "per diem"],
        summary="Règles de réservation et indemnités de déplacement.",
        sections=[
            sec(
                "Transport",
                "Le train est privilégié pour tout trajet de moins de 4 heures. Les vols sont réservés en classe économique. "
                "Les réservations passent par l'agence de voyage de l'entreprise.",
            ),
            sec(
                "Indemnités",
                "Le per diem est de 60 euros par jour en France et de 80 euros par jour dans l'Union européenne. "
                "Les frais de taxi sont remboursés sur justificatif, hors trajets domicile-travail.",
            ),
        ],
        faqs=[
            faq(
                "Quel est le per diem pour un déplacement en France ?",
                "Le per diem est de 60 euros par jour en France et de 80 euros dans l'Union européenne.",
            ),
            faq(
                "Les vols sont-ils réservés en quelle classe ?",
                "Les vols sont réservés en classe économique.",
            ),
        ],
    ),
]
