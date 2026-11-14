"""Company-wide policy documents (12 logical documents)."""

from __future__ import annotations

from src.data_gen.catalog_common import Document, doc, faq, sec, single, version

_DEPT = "policy"
_OWNER = "Direction Juridique et Conformité"

POLICY_DOCUMENTS: list[Document] = [
    # ----------------------------------------------------------- 1. code de conduite
    single(
        doc_id="pol-code-conduite",
        title="Code de conduite",
        department=_DEPT,
        confidentiality="public",
        owner=_OWNER,
        date="2025-01-01",
        tags=["éthique", "conduite", "cadeaux", "conflit d'intérêts"],
        summary="Principes de conduite professionnelle, cadeaux et conflits d'intérêts.",
        sections=[
            sec(
                "Principes généraux",
                "Chaque collaborateur s'engage à agir avec intégrité, à respecter les personnes et à protéger les actifs de l'entreprise. "
                "Les conflits d'intérêts doivent être déclarés à son manager et à la conformité.",
            ),
            sec(
                "Cadeaux et invitations",
                "Les cadeaux d'une valeur supérieure à 50 euros doivent être refusés ou déclarés. Les invitations doivent rester "
                "raisonnables et ne jamais influencer une décision professionnelle.",
            ),
        ],
        faqs=[
            faq(
                "À partir de quel montant un cadeau doit-il être déclaré ?",
                "Les cadeaux d'une valeur supérieure à 50 euros doivent être refusés ou déclarés.",
            ),
            faq(
                "Comment gérer un conflit d'intérêts ?",
                "Un conflit d'intérêts doit être déclaré à son manager et à la conformité.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 2. télétravail
    doc(
        doc_id="pol-teletravail",
        title="Politique générale de télétravail",
        department=_DEPT,
        owner=_OWNER,
        tags=["télétravail", "hybride", "organisation", "indemnité"],
        versions=[
            version(
                version="1.0",
                status="superseded",
                date="2024-02-01",
                confidentiality="public",
                summary="Ancienne politique : 2 jours de télétravail par semaine.",
                sections=[
                    sec(
                        "Organisation",
                        "Les employés pouvaient télétravailler 2 jours par semaine après 6 mois d'ancienneté. Aucune indemnité "
                        "de télétravail n'était prévue.",
                    )
                ],
                faqs=[
                    faq(
                        "Combien de jours de télétravail étaient autorisés auparavant ?",
                        "L'ancienne politique autorisait 2 jours de télétravail par semaine après 6 mois d'ancienneté.",
                    )
                ],
            ),
            version(
                version="2.0",
                status="current",
                date="2026-01-01",
                confidentiality="public",
                summary="Politique actuelle : 3 jours de télétravail, 1 jour flexible et indemnité de 200 euros.",
                sections=[
                    sec(
                        "Organisation hybride",
                        "Les employés peuvent télétravailler jusqu'à 3 jours par semaine, dont un jour flexible choisi librement. "
                        "La présence sur site reste obligatoire au moins 2 jours par semaine.",
                        "Une période d'essai de 3 mois s'applique aux nouveaux employés avant d'accéder au télétravail régulier.",
                    ),
                    sec(
                        "Indemnité et équipement",
                        "Une indemnité annuelle de 200 euros est versée pour couvrir les frais de télétravail. "
                        "L'entreprise fournit un ordinateur portable et participe à l'achat d'un siège ergonomique à hauteur de 100 euros.",
                    ),
                ],
                faqs=[
                    faq(
                        "Combien de jours de télétravail par semaine ?",
                        "Les employés peuvent télétravailler jusqu'à 3 jours par semaine, avec au moins 2 jours sur site.",
                    ),
                    faq(
                        "Quelle est l'indemnité annuelle de télétravail ?",
                        "L'indemnité annuelle de télétravail est de 200 euros.",
                    ),
                    faq(
                        "Y a-t-il une période d'essai pour le télétravail ?",
                        "Oui, une période d'essai de 3 mois s'applique aux nouveaux employés.",
                    ),
                ],
            ),
        ],
    ),
    # ------------------------------------------------------- 3. données personnelles
    doc(
        doc_id="pol-donnees-personnelles",
        title="Protection des données personnelles (RGPD)",
        department=_DEPT,
        owner=_OWNER,
        tags=["RGPD", "données personnelles", "DPO", "conservation"],
        versions=[
            version(
                version="1.0",
                status="superseded",
                date="2024-05-25",
                confidentiality="public",
                summary="Ancienne politique RGPD : conservation 5 ans et DPO historique.",
                sections=[
                    sec(
                        "Conservation et contact",
                        "Les données de candidats étaient conservées 5 ans. Le DPO était joignable à l'adresse dpo@ancien-domaine.example. "
                        "Les demandes d'accès étaient traitées sous 45 jours.",
                    )
                ],
                faqs=[
                    faq(
                        "Quelle était la durée de conservation des données de candidats ?",
                        "Les données de candidats étaient conservées 5 ans dans l'ancienne politique.",
                    )
                ],
            ),
            version(
                version="2.0",
                status="current",
                date="2026-02-01",
                confidentiality="public",
                summary="Politique RGPD actuelle : conservation 3 ans, DPO et droits sous 30 jours.",
                sections=[
                    sec(
                        "Conservation",
                        "Les données de candidats sont conservées 3 ans après le dernier contact. Les données de paie sont conservées "
                        "5 ans conformément aux obligations comptables.",
                    ),
                    sec(
                        "Droits des personnes",
                        "Toute personne peut exercer ses droits d'accès, de rectification et d'effacement auprès du DPO à l'adresse "
                        "dpo@nova-tech.example. Une réponse est apportée sous 30 jours.",
                        "En cas de violation de données, la notification à l'autorité de contrôle intervient dans les 72 heures.",
                    ),
                ],
                faqs=[
                    faq(
                        "Combien de temps sont conservées les données de candidats ?",
                        "Les données de candidats sont conservées 3 ans après le dernier contact.",
                    ),
                    faq(
                        "Sous quel délai le DPO répond-il à une demande de droit d'accès ?",
                        "Le DPO répond sous 30 jours.",
                    ),
                    faq(
                        "Quel est le délai de notification d'une violation de données ?",
                        "La violation de données est notifiée à l'autorité de contrôle dans les 72 heures.",
                    ),
                ],
            ),
        ],
    ),
    # ---------------------------------------------------------- 4. sécurité info
    single(
        doc_id="pol-securite-info",
        title="Charte de sécurité de l'information",
        department=_DEPT,
        confidentiality="internal",
        owner="RSSI",
        date="2026-01-15",
        tags=["sécurité", "classification", "incident", "information"],
        summary="Classification des informations et obligations de sécurité.",
        sections=[
            sec(
                "Classification",
                "Les informations sont classées en quatre niveaux : public, internal, confidential et restricted. "
                "Chaque collaborateur doit vérifier la classification avant de partager un document.",
            ),
            sec(
                "Obligations",
                "Tout incident de sécurité doit être signalé au SOC dans l'heure. Le bureau doit être laissé propre et les documents "
                "confidentiels rangés sous clé. L'utilisation de clés USB personnelles est interdite.",
            ),
        ],
        faqs=[
            faq(
                "Quels sont les quatre niveaux de classification des informations ?",
                "Les niveaux sont public, internal, confidential et restricted.",
            ),
            faq(
                "Dans quel délai signaler un incident de sécurité ?",
                "Tout incident de sécurité doit être signalé au SOC dans l'heure.",
            ),
        ],
    ),
    # ---------------------------------------------------------- 5. achats durables
    single(
        doc_id="pol-achats-durables",
        title="Politique d'achats durables",
        department=_DEPT,
        confidentiality="public",
        owner=_OWNER,
        date="2025-04-22",
        tags=["durable", "RSE", "achats", "environnement"],
        summary="Critères environnementaux dans les achats et objectifs RSE.",
        sections=[
            sec(
                "Critères",
                "Au moins 30 pour cent des achats annuels doivent intégrer un critère environnemental. Les fournisseurs sont évalués "
                "sur leur politique carbone et leur gestion des déchets.",
            ),
            sec(
                "Objectifs",
                "L'entreprise vise une réduction de 25 pour cent des émissions liées aux achats d'ici 2028. "
                "Un rapport annuel présente les progrès et les actions engagées.",
            ),
        ],
        faqs=[
            faq(
                "Quelle part des achats doit intégrer un critère environnemental ?",
                "Au moins 30 pour cent des achats annuels doivent intégrer un critère environnemental.",
            ),
            faq(
                "Quel est l'objectif de réduction des émissions liées aux achats ?",
                "L'entreprise vise une réduction de 25 pour cent d'ici 2028.",
            ),
        ],
    ),
    # --------------------------------------------------------- 6. anti-corruption
    single(
        doc_id="pol-anti-corruption",
        title="Politique anti-corruption",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-03-01",
        tags=["corruption", "conformité", "paiements", "fournisseurs"],
        summary="Interdiction des paiements de facilitation et due diligence.",
        sections=[
            sec(
                "Interdictions",
                "Les paiements de facilitation sont interdits en toutes circonstances. Aucun collaborateur ne doit offrir ou accepter "
                "un avantage indu à un agent public ou à un partenaire commercial.",
            ),
            sec(
                "Prévention",
                "Une due diligence est réalisée pour les fournisseurs et intermédiaires à risque élevé. Les signalements peuvent être "
                "faits via le dispositif d'alerte éthique.",
            ),
        ],
        faqs=[
            faq(
                "Les paiements de facilitation sont-ils autorisés ?",
                "Non, les paiements de facilitation sont interdits en toutes circonstances.",
            ),
            faq(
                "Comment signaler un soupçon de corruption ?",
                "Les soupçons peuvent être signalés via le dispositif d'alerte éthique.",
            ),
        ],
    ),
    # ----------------------------------------------------------- 7. harcèlement
    single(
        doc_id="pol-harcelement",
        title="Prévention du harcèlement",
        department=_DEPT,
        confidentiality="public",
        owner=_OWNER,
        date="2025-01-20",
        tags=["harcèlement", "prévention", "signalement", "protection"],
        summary="Définition du harcèlement et procédure de signalement.",
        sections=[
            sec(
                "Définition",
                "Le harcèlement sexuel ou moral est interdit. Il se caractérise par des propos ou comportements répétés qui dégradent "
                "les conditions de travail ou portent atteinte à la dignité.",
            ),
            sec(
                "Signalement et protection",
                "Les victimes ou témoins peuvent alerter les RH ou le référent harcèlement. Les signalements sont traités de manière "
                "confidentielle et aucune mesure de rétorsion n'est tolérée.",
            ),
        ],
        faqs=[
            faq(
                "Qui peut être alerté en cas de harcèlement ?",
                "Les victimes ou témoins peuvent alerter les RH ou le référent harcèlement, de manière confidentielle.",
            ),
            faq(
                "Les signalements de harcèlement sont-ils confidentiels ?",
                "Oui, les signalements sont traités de manière confidentielle et aucune rétorsion n'est tolérée.",
            ),
        ],
    ),
    # --------------------------------------------------------------- 8. égalité
    single(
        doc_id="pol-egalite",
        title="Égalité professionnelle",
        department=_DEPT,
        confidentiality="public",
        owner=_OWNER,
        date="2025-03-08",
        tags=["égalité", "parité", "diversité", "rémunération"],
        summary="Objectifs de parité et actions contre les écarts salariaux.",
        sections=[
            sec(
                "Objectifs de parité",
                "L'entreprise vise au moins 40 pour cent de femmes dans les postes de management d'ici 2027. "
                "Les comités de recrutement doivent être mixtes.",
            ),
            sec(
                "Égalité salariale",
                "Un diagnostic des écarts salariaux est réalisé chaque année. Les écarts non justifiés doivent être corrigés "
                "dans un délai de 6 mois.",
            ),
        ],
        faqs=[
            faq(
                "Quel objectif de parité dans les postes de management ?",
                "L'entreprise vise au moins 40 pour cent de femmes dans les postes de management d'ici 2027.",
            ),
            faq(
                "À quelle fréquence le diagnostic des écarts salariaux est-il réalisé ?",
                "Un diagnostic des écarts salariaux est réalisé chaque année.",
            ),
        ],
    ),
    # ---------------------------------------------------------- 9. whistleblowing
    single(
        doc_id="pol-whistleblowing",
        title="Dispositif d'alerte éthique",
        department=_DEPT,
        confidentiality="confidential",
        owner=_OWNER,
        date="2025-02-10",
        tags=["alerte", "éthique", "lanceur d'alerte", "confidentiel"],
        summary="Canal d'alerte, anonymat et protection des lanceurs d'alerte.",
        sections=[
            sec(
                "Canal d'alerte",
                "Le dispositif d'alerte est accessible via la plateforme ethique@nova-tech.example. Les signalements peuvent être "
                "déposés de manière anonyme.",
            ),
            sec(
                "Traitement et protection",
                "Le comité d'éthique accuse réception sous 7 jours et traite le dossier sous 30 jours. "
                "Les lanceurs d'alerte de bonne foi sont protégés contre toute mesure de rétorsion.",
            ),
        ],
        faqs=[
            faq(
                "Comment déposer une alerte éthique ?",
                "Les alertes peuvent être déposées via la plateforme ethique@nova-tech.example, de manière anonyme.",
            ),
            faq(
                "Quel est le délai de traitement d'une alerte éthique ?",
                "Le comité d'éthique accuse réception sous 7 jours et traite le dossier sous 30 jours.",
            ),
        ],
    ),
    # --------------------------------------------------------------- 10. mobilité
    single(
        doc_id="pol-mobilite",
        title="Mobilité durable",
        department=_DEPT,
        confidentiality="public",
        owner=_OWNER,
        date="2025-06-01",
        tags=["mobilité", "vélo", "transport", "environnement"],
        summary="Forfait vélo et prise en charge des transports en commun.",
        sections=[
            sec(
                "Forfait mobilités durables",
                "L'entreprise verse un forfait vélo de 0,25 euro par kilomètre, plafonné à 300 euros par an. "
                "Les abonnements de transports en commun sont pris en charge à 50 pour cent.",
            ),
            sec(
                "Covoiturage",
                "Les places de parking réservées au covoiturage sont gratuites. Une plateforme interne permet de trouver des trajets "
                "avec des collègues.",
            ),
        ],
        faqs=[
            faq(
                "Quel est le montant du forfait vélo ?",
                "Le forfait vélo est de 0,25 euro par kilomètre, plafonné à 300 euros par an.",
            ),
            faq(
                "Quelle est la prise en charge des transports en commun ?",
                "Les abonnements de transports en commun sont pris en charge à 50 pour cent.",
            ),
        ],
    ),
    # ------------------------------------------------------ 11. réseaux sociaux
    single(
        doc_id="pol-reseaux-sociaux",
        title="Usage des réseaux sociaux",
        department=_DEPT,
        confidentiality="public",
        owner=_OWNER,
        date="2025-05-05",
        tags=["réseaux sociaux", "communication", "confidentialité", "image"],
        summary="Règles de communication personnelle et professionnelle en ligne.",
        sections=[
            sec(
                "Règles générales",
                "Les collaborateurs ne doivent pas publier d'informations confidentielles ou de photos de collègues sans accord. "
                "La prise de parole au nom de l'entreprise est réservée à la direction de la communication.",
            ),
            sec(
                "Prise de parole personnelle",
                "En cas de prise de parole personnelle sur un sujet lié à l'entreprise, il est recommandé de préciser que les propos "
                "sont personnels. Les contenus haineux ou discriminatoires sont interdits.",
            ),
        ],
        faqs=[
            faq(
                "Peut-on publier des informations confidentielles sur les réseaux sociaux ?",
                "Non, il est interdit de publier des informations confidentielles ou des photos de collègues sans accord.",
            ),
            faq(
                "Qui peut parler au nom de l'entreprise sur les réseaux sociaux ?",
                "La prise de parole au nom de l'entreprise est réservée à la direction de la communication.",
            ),
        ],
    ),
    # ------------------------------------------------------------ 12. IA éthique
    single(
        doc_id="pol-ia-ethique",
        title="IA responsable et éthique",
        department=_DEPT,
        confidentiality="public",
        owner=_OWNER,
        date="2026-02-20",
        tags=["IA", "éthique", "biais", "transparence", "gouvernance"],
        summary="Principes d'IA responsable et gouvernance des systèmes d'IA.",
        sections=[
            sec(
                "Principes",
                "Les systèmes d'IA utilisés par l'entreprise doivent être transparents, explicables et supervisés par un humain. "
                "Les décisions impactant les personnes ne peuvent pas être entièrement automatisées.",
            ),
            sec(
                "Gouvernance",
                "Tout système d'IA est inscrit au registre des systèmes d'IA. Une analyse de risque et de biais est réalisée avant "
                "mise en production et revue chaque année.",
            ),
        ],
        faqs=[
            faq(
                "Les décisions impactant les personnes peuvent-elles être automatisées ?",
                "Non, les décisions impactant les personnes doivent rester supervisées par un humain.",
            ),
            faq(
                "Quand réalise-t-on l'analyse de risque d'un système d'IA ?",
                "L'analyse de risque et de biais est réalisée avant mise en production et revue chaque année.",
            ),
        ],
    ),
]
