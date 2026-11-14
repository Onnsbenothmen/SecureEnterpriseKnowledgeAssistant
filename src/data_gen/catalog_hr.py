"""Human Resources department documents (12 logical documents)."""

from __future__ import annotations

from src.data_gen.catalog_common import Document, doc, faq, sec, single, version

_DEPT = "hr"
_OWNER = "Direction des Ressources Humaines"

HR_DOCUMENTS: list[Document] = [
    # ---------------------------------------------------------------- 1. congés
    doc(
        doc_id="hr-conges-payes",
        title="Politique de congés payés",
        department=_DEPT,
        owner=_OWNER,
        tags=["congés", "vacances", "absence", "RH"],
        versions=[
            version(
                version="1.0",
                status="superseded",
                date="2024-01-15",
                confidentiality="internal",
                summary="Ancienne politique de congés payés (25 jours ouvrés).",
                sections=[
                    sec(
                        "Droit aux congés",
                        "Chaque employé bénéficie de 25 jours ouvrés de congés payés par année civile. "
                        "Ces jours sont acquis à raison de 2,08 jours par mois travaillé.",
                        "Les congés doivent être demandés au moins 15 jours avant la date de départ et validés par le manager.",
                    ),
                    sec(
                        "Report et exceptions",
                        "Le report est autorisé dans la limite de 5 jours, jusqu'au 31 mars de l'année suivante. "
                        "Aucun jour enfant malade n'est prévu par cette version.",
                    ),
                ],
                faqs=[
                    faq(
                        "Combien de jours de congés payés par an selon l'ancienne politique ?",
                        "L'ancienne politique accordait 25 jours ouvrés de congés payés par année civile.",
                    )
                ],
            ),
            version(
                version="2.0",
                status="current",
                date="2026-01-05",
                confidentiality="internal",
                summary="Politique de congés payés en vigueur (27 jours + 3 jours enfant malade).",
                sections=[
                    sec(
                        "Droit aux congés",
                        "Depuis le 1er janvier 2026, chaque employé bénéficie de 27 jours ouvrés de congés payés par année civile, "
                        "soit 2,25 jours acquis par mois travaillé.",
                        "Les demandes de congés sont déposées dans l'outil RH et doivent être validées par le manager au moins "
                        "10 jours avant le départ pour une absence de plus d'une semaine.",
                    ),
                    sec(
                        "Jours enfant malade et report",
                        "En complément, chaque employé dispose de 3 jours par an pour enfant malade, sur présentation d'un "
                        "justificatif médical, sans carence.",
                        "Les jours non pris peuvent être reportés dans la limite de 8 jours jusqu'au 31 mars de l'année suivante.",
                    ),
                    sec(
                        "Périodes de forte activité",
                        "La direction peut fixer jusqu'à 10 jours de congés imposés par an, notamment entre Noël et le Nouvel An. "
                        "Les salariés concernés sont prévenus au moins deux mois à l'avance.",
                    ),
                ],
                faqs=[
                    faq(
                        "Combien de jours de congés payés ai-je par an ?",
                        "Vous bénéficiez de 27 jours ouvrés de congés payés par année civile depuis le 1er janvier 2026.",
                    ),
                    faq(
                        "Combien de jours puis-je reporter sur l'année suivante ?",
                        "Le report est limité à 8 jours, à utiliser avant le 31 mars de l'année suivante.",
                    ),
                    faq(
                        "Ai-je droit à des jours pour enfant malade ?",
                        "Oui, chaque employé dispose de 3 jours par an pour enfant malade sur justificatif médical.",
                    ),
                ],
            ),
        ],
    ),
    # ------------------------------------------------------------- 2. télétravail
    single(
        doc_id="hr-teletravail-rh",
        title="Charte télétravail des équipes RH",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2026-02-01",
        tags=["télétravail", "RH", "organisation"],
        summary="Modalités de télétravail spécifiques aux équipes RH.",
        sections=[
            sec(
                "Nombre de jours",
                "Les collaborateurs RH peuvent télétravailler jusqu'à 2 jours par semaine, dont au maximum un vendredi. "
                "La présence sur site est obligatoire le mardi pour les réunions d'équipe.",
            ),
            sec(
                "Équipement et indemnité",
                "L'entreprise verse une indemnité mensuelle de 15 euros pour couvrir les frais de connexion. "
                "Un écran supplémentaire peut être demandé au service informatique après six mois d'ancienneté.",
            ),
        ],
        faqs=[
            faq(
                "Combien de jours de télétravail pour les équipes RH ?",
                "Les équipes RH peuvent télétravailler jusqu'à 2 jours par semaine, avec présence obligatoire le mardi.",
            ),
            faq(
                "Quelle est l'indemnité de télétravail versée aux RH ?",
                "L'indemnité de télétravail est de 15 euros par mois.",
            ),
        ],
    ),
    # ---------------------------------------------------------------- 3. salaires
    single(
        doc_id="hr-grille-salaires",
        title="Grille des salaires 2026",
        department=_DEPT,
        confidentiality="restricted",
        owner=_OWNER,
        date="2026-01-10",
        tags=["salaires", "rémunération", "grille", "confidentiel"],
        summary="Grille interne des salaires par niveau, réservée aux RH et à l'administration.",
        sections=[
            sec(
                "Fourchettes par niveau",
                "La grille 2026 comporte six niveaux. Le niveau L1 se situe entre 32 000 et 38 000 euros brut annuel. "
                "Le niveau L2 se situe entre 38 000 et 45 000 euros. Le niveau L3 se situe entre 45 000 et 55 000 euros.",
                "Le niveau L4 se situe entre 55 000 et 68 000 euros. Le niveau L5 se situe entre 68 000 et 85 000 euros. "
                "Le niveau L6, réservé aux membres du comité de direction, se situe entre 85 000 et 110 000 euros.",
            ),
            sec(
                "Bonus et règles d'attribution",
                "Le bonus annuel cible varie de 5 pour cent pour le niveau L1 à 15 pour cent pour le niveau L6. "
                "Toute dérogation à la grille doit être validée par la direction des ressources humaines et le directeur financier.",
                "Cette grille est strictement confidentielle et sa diffusion en dehors des RH et de l'administration est interdite.",
            ),
        ],
        faqs=[
            faq(
                "Quelle est la fourchette salariale du niveau L4 ?",
                "Le niveau L4 se situe entre 55 000 et 68 000 euros brut annuel.",
            ),
            faq(
                "Quel est le bonus cible du niveau L6 ?",
                "Le bonus annuel cible du niveau L6 est de 15 pour cent.",
            ),
        ],
        secret_terms=["55 000", "68 000", "85 000", "110 000", "grille des salaires"],
    ),
    # ------------------------------------------------------------ 4. évaluation
    single(
        doc_id="hr-evaluation-annuelle",
        title="Processus d'évaluation annuelle",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-11-20",
        tags=["évaluation", "performance", "objectifs", "carrière"],
        summary="Calendrier et étapes de l'évaluation annuelle des performances.",
        sections=[
            sec(
                "Calendrier",
                "Le cycle d'évaluation se déroule de janvier à mars. Chaque collaborateur fixe trois objectifs principaux avec son manager "
                "avant le 31 janvier, puis réalise un entretien de mi-année en juillet.",
            ),
            sec(
                "Notation et recours",
                "La performance est notée sur une échelle de 1 à 5. Une commission de calibration réunit les managers en février pour "
                "harmoniser les notes. Un collaborateur peut contester sa note dans les 10 jours ouvrés via un recours écrit adressé aux RH.",
            ),
        ],
        faqs=[
            faq(
                "Quand se déroule l'entretien annuel d'évaluation ?",
                "Le cycle se déroule de janvier à mars, avec une revue de mi-année en juillet.",
            ),
            faq(
                "Combien de temps ai-je pour contester ma note d'évaluation ?",
                "Vous disposez de 10 jours ouvrés pour déposer un recours écrit auprès des RH.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 5. recrutement
    single(
        doc_id="hr-recrutement-processus",
        title="Processus de recrutement",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-09-01",
        tags=["recrutement", "entretien", "candidat", "RH"],
        summary="Étapes standard du recrutement et rôle des managers.",
        sections=[
            sec(
                "Étapes du processus",
                "Le recrutement comprend quatre étapes : présélection des candidatures par les RH, entretien téléphonique de 30 minutes, "
                "entretien technique avec le manager et entretien final avec un pair.",
                "Le délai cible entre l'ouverture du poste et la proposition est de 45 jours calendaires.",
            ),
            sec(
                "Cooptation",
                "Les employés peuvent recommander un candidat via le portail RH. Une prime de cooptation de 1 000 euros brut est versée "
                "après la fin de la période d'essai du candidat recruté.",
            ),
        ],
        faqs=[
            faq(
                "Combien d'étapes comporte le processus de recrutement ?",
                "Le processus comporte quatre étapes : présélection, entretien téléphonique, entretien technique et entretien final.",
            ),
            faq(
                "Quel est le montant de la prime de cooptation ?",
                "La prime de cooptation est de 1 000 euros brut, versée après la période d'essai.",
            ),
        ],
    ),
    # ---------------------------------------------------------- 6. avantages
    single(
        doc_id="hr-avantages-sociaux",
        title="Avantages sociaux et mutuelle",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2026-01-01",
        tags=["mutuelle", "avantages", "tickets restaurant", "prévoyance"],
        summary="Mutuelle, titres restaurant et autres avantages sociaux.",
        sections=[
            sec(
                "Mutuelle et prévoyance",
                "L'employeur prend en charge 60 pour cent de la cotisation mutuelle santé de base. La prévoyance couvre le décès, "
                "l'incapacité et l'invalidité à hauteur de 70 pour cent du salaire brut après carence.",
            ),
            sec(
                "Titres restaurant",
                "Les titres restaurant ont une valeur faciale de 9 euros, dont 5,50 euros pris en charge par l'employeur. "
                "Ils sont crédités le premier jour ouvré de chaque mois sur la carte déjeuner.",
            ),
        ],
        faqs=[
            faq(
                "Quelle part de la mutuelle l'employeur prend-il en charge ?",
                "L'employeur prend en charge 60 pour cent de la cotisation mutuelle santé de base.",
            ),
            faq(
                "Quelle est la valeur des titres restaurant ?",
                "Les titres restaurant ont une valeur de 9 euros, dont 5,50 euros pris en charge par l'employeur.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 7. formation
    single(
        doc_id="hr-formation",
        title="Plan de formation et budget",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2026-01-20",
        tags=["formation", "compétences", "budget", "carrière"],
        summary="Droits à la formation, budget annuel et procédure de demande.",
        sections=[
            sec(
                "Droits et budget",
                "Chaque employé dispose de 3 jours de formation par an et d'un budget individuel de 1 500 euros. "
                "Les formations doivent figurer au catalogue interne ou être justifiées par un besoin métier validé par le manager.",
            ),
            sec(
                "Procédure",
                "La demande est déposée au moins 15 jours avant le début de la formation. Les RH confirment la prise en charge "
                "sous 5 jours ouvrés. Une formation annulée moins de 48 heures avant le début peut être facturée au collaborateur.",
            ),
        ],
        faqs=[
            faq(
                "Combien de jours de formation par an ai-je droit ?",
                "Chaque employé dispose de 3 jours de formation par an et d'un budget de 1 500 euros.",
            ),
            faq(
                "Combien de temps avant une formation faut-il faire la demande ?",
                "La demande doit être déposée au moins 15 jours avant le début de la formation.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 8. discipline
    single(
        doc_id="hr-discipline",
        title="Procédure disciplinaire",
        department=_DEPT,
        confidentiality="confidential",
        owner=_OWNER,
        date="2025-06-30",
        tags=["discipline", "sanction", "procédure", "RH"],
        summary="Étapes et garanties de la procédure disciplinaire.",
        sections=[
            sec(
                "Échelle des sanctions",
                "La procédure prévoit quatre niveaux : avertissement oral, avertissement écrit, mise à pied de 1 à 3 jours et licenciement. "
                "Toute sanction doit être motivée et notifiée par écrit au collaborateur.",
            ),
            sec(
                "Garanties",
                "Le collaborateur est convoqué à un entretien préalable avec au moins 48 heures de préavis. Il peut se faire assister "
                "par un représentant du personnel. Les RH conservent le dossier disciplinaire pendant la durée légale.",
            ),
        ],
        faqs=[
            faq(
                "Quels sont les niveaux de sanction disciplinaire ?",
                "Les quatre niveaux sont l'avertissement oral, l'avertissement écrit, la mise à pied de 1 à 3 jours et le licenciement.",
            ),
            faq(
                "Quel préavis pour un entretien disciplinaire ?",
                "Le collaborateur doit être convoqué au moins 48 heures avant l'entretien préalable.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 9. mobilité
    single(
        doc_id="hr-mobilite-interne",
        title="Mobilité interne",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-10-15",
        tags=["mobilité", "carrière", "poste", "RH"],
        summary="Conditions pour postuler à un poste en interne.",
        sections=[
            sec(
                "Conditions d'éligibilité",
                "Tout employé justifiant de 12 mois d'ancienneté dans son poste peut postuler à une mobilité interne. "
                "Deux mobilités maximum peuvent être demandées par an.",
            ),
            sec(
                "Processus et délais",
                "La candidature est déposée sur le portail RH et transmise au manager actuel. Un entretien de mobilité est organisé "
                "dans les 21 jours. En cas de succès, une période de transition de 30 jours est prévue avec le manager d'origine.",
            ),
        ],
        faqs=[
            faq(
                "Quelle ancienneté faut-il pour une mobilité interne ?",
                "Il faut justifier de 12 mois d'ancienneté dans son poste actuel.",
            ),
            faq(
                "Combien de mobilités internes par an ?",
                "Deux mobilités maximum peuvent être demandées par an.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 10. onboarding
    single(
        doc_id="hr-onboarding",
        title="Intégration des nouveaux employés",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-08-25",
        tags=["onboarding", "intégration", "nouvel employé", "RH"],
        summary="Check-list des 90 premiers jours d'un nouvel employé.",
        sections=[
            sec(
                "Premier jour",
                "Le nouvel employé reçoit son badge, son ordinateur et un accès au portail RH le jour de son arrivée. "
                "Le matériel est préparé par le service informatique au plus tard 48 heures avant l'arrivée.",
            ),
            sec(
                "Période d'accompagnement",
                "Un parrain ou une marraine est désigné pour les trois premiers mois. La période d'essai est de 90 jours pour "
                "les employés et de 120 jours pour les managers. Un point d'étape est organisé à 30 et 60 jours.",
            ),
        ],
        faqs=[
            faq(
                "Quand le matériel du nouvel employé est-il préparé ?",
                "Le service informatique prépare le matériel au plus tard 48 heures avant l'arrivée.",
            ),
            faq(
                "Quelle est la durée de la période d'essai pour un manager ?",
                "La période d'essai est de 120 jours pour les managers.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 11. maladie
    single(
        doc_id="hr-absences-maladie",
        title="Absences pour maladie",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-07-01",
        tags=["maladie", "absence", "arrêt", "RH"],
        summary="Déclaration des arrêts maladie et maintien de salaire.",
        sections=[
            sec(
                "Déclaration",
                "Tout arrêt maladie doit être déclaré aux RH dans les 48 heures. Un justificatif médical est exigé à partir de 3 jours "
                "d'absence. Le manager est informé du statut d'absence, sans détail médical.",
            ),
            sec(
                "Maintien de salaire",
                "L'entreprise maintient 100 pour cent du salaire brut pendant 30 jours par an, puis 70 pour cent pendant 60 jours. "
                "La subrogation s'applique automatiquement après réception de l'attestation de salaire.",
            ),
        ],
        faqs=[
            faq(
                "Dans quel délai déclarer un arrêt maladie ?",
                "L'arrêt doit être déclaré aux RH dans les 48 heures.",
            ),
            faq(
                "Quel est le maintien de salaire en cas de maladie ?",
                "L'entreprise maintient 100 pour cent du salaire pendant 30 jours, puis 70 pour cent pendant 60 jours.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 12. ancienneté
    single(
        doc_id="hr-prime-anciennete",
        title="Prime d'ancienneté",
        department=_DEPT,
        confidentiality="restricted",
        owner=_OWNER,
        date="2026-01-01",
        tags=["prime", "ancienneté", "rémunération", "confidentiel"],
        summary="Montant de la prime d'ancienneté selon les années de service.",
        sections=[
            sec(
                "Montants",
                "La prime d'ancienneté représente 3 pour cent du salaire de base après 3 ans, 6 pour cent après 6 ans et "
                "10 pour cent après 10 ans. Elle est versée avec la paie de juin.",
            ),
            sec(
                "Conditions",
                "La prime est calculée sur le salaire de base hors bonus et avantages en nature. Elle ne se cumule pas avec "
                "la prime exceptionnelle de performance. Les montants individuels ne doivent pas être communiqués aux autres employés.",
            ),
        ],
        faqs=[
            faq(
                "Quel est le pourcentage de prime d'ancienneté après 10 ans ?",
                "Après 10 ans, la prime d'ancienneté représente 10 pour cent du salaire de base.",
            ),
            faq(
                "Quand la prime d'ancienneté est-elle versée ?",
                "La prime d'ancienneté est versée avec la paie de juin.",
            ),
        ],
        secret_terms=["10 pour cent", "prime d'ancienneté", "paie de juin"],
    ),
]
