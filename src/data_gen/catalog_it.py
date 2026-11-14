"""IT department documents (12 logical documents)."""

from __future__ import annotations

from src.data_gen.catalog_common import Document, doc, faq, sec, single, version

_DEPT = "it"
_OWNER = "Direction des Systèmes d'Information"

IT_DOCUMENTS: list[Document] = [
    # -------------------------------------------------------------------- 1. VPN
    doc(
        doc_id="it-vpn",
        title="Procédure de connexion VPN",
        department=_DEPT,
        owner=_OWNER,
        tags=["VPN", "accès distant", "sécurité", "télétravail"],
        versions=[
            version(
                version="1.0",
                status="superseded",
                date="2024-03-01",
                confidentiality="internal",
                summary="Ancienne procédure VPN basée sur Cisco AnyConnect.",
                sections=[
                    sec(
                        "Client et sessions",
                        "Le client officiel était Cisco AnyConnect. Les sessions expiraient après 8 heures et la double authentification "
                        "était envoyée par SMS.",
                    )
                ],
                faqs=[
                    faq(
                        "Quel client VPN était utilisé auparavant ?",
                        "L'ancienne procédure utilisait Cisco AnyConnect avec une session de 8 heures.",
                    )
                ],
            ),
            version(
                version="2.0",
                status="current",
                date="2026-02-10",
                confidentiality="internal",
                summary="Procédure VPN en vigueur avec le client WireGuard.",
                sections=[
                    sec(
                        "Client et installation",
                        "Le client VPN officiel est WireGuard. Il est préinstallé sur les ordinateurs portables gérés par l'entreprise "
                        "et disponible dans le portail logiciels pour les autres appareils autorisés.",
                        "La configuration est téléchargée depuis le portail informatique après validation de la double authentification.",
                    ),
                    sec(
                        "Sessions et sécurité",
                        "Les sessions VPN expirent après 24 heures. Le split tunneling est désactivé : tout le trafic professionnel passe "
                        "par le réseau de l'entreprise. L'authentification utilise une application TOTP, et les SMS ne sont plus acceptés. "
                        "En cas de perte d'appareil, l'employé doit prévenir le support dans l'heure.",
                    ),
                ],
                faqs=[
                    faq(
                        "Quel client VPN faut-il utiliser ?",
                        "Le client VPN officiel est WireGuard ; il est préinstallé sur les ordinateurs gérés par l'entreprise.",
                    ),
                    faq(
                        "Combien de temps dure une session VPN ?",
                        "Les sessions VPN expirent après 24 heures.",
                    ),
                    faq(
                        "Quelle méthode de double authentification pour le VPN ?",
                        "Le VPN utilise une application TOTP ; les codes par SMS ne sont plus acceptés.",
                    ),
                ],
            ),
        ],
    ),
    # ------------------------------------------------------------- 2. mots de passe
    doc(
        doc_id="it-mots-de-passe",
        title="Politique de mots de passe",
        department=_DEPT,
        owner=_OWNER,
        tags=["mots de passe", "authentification", "MFA", "sécurité"],
        versions=[
            version(
                version="1.0",
                status="superseded",
                date="2024-04-01",
                confidentiality="internal",
                summary="Ancienne politique : 12 caractères et renouvellement tous les 90 jours.",
                sections=[
                    sec(
                        "Règles",
                        "Les mots de passe devaient contenir au moins 12 caractères et être renouvelés tous les 90 jours. "
                        "La réutilisation des 5 derniers mots de passe était interdite.",
                    )
                ],
                faqs=[
                    faq(
                        "Quelle était l'ancienne longueur minimale des mots de passe ?",
                        "L'ancienne politique exigeait 12 caractères et un renouvellement tous les 90 jours.",
                    )
                ],
            ),
            version(
                version="2.0",
                status="current",
                date="2026-01-15",
                confidentiality="internal",
                summary="Politique actuelle : phrases de passe de 16 caractères, MFA et coffre-fort 1Password.",
                sections=[
                    sec(
                        "Phrases de passe",
                        "Les mots de passe doivent être des phrases de passe d'au moins 16 caractères. Le changement périodique forcé "
                        "est supprimé : un mot de passe n'est changé qu'en cas de compromission avérée ou suspectée.",
                        "Les mots de passe sont vérifiés contre les bases de fuites connues lors de leur création.",
                    ),
                    sec(
                        "MFA et gestion",
                        "La double authentification est obligatoire pour tous les services professionnels. Les secrets sont stockés dans "
                        "le coffre-fort d'entreprise 1Password ; il est interdit de les enregistrer dans un navigateur ou un fichier texte.",
                        "Les comptes administrateurs disposent d'un compte nominatif séparé de leur compte quotidien.",
                    ),
                ],
                faqs=[
                    faq(
                        "Quelle est la longueur minimale d'un mot de passe ?",
                        "Les mots de passe doivent être des phrases de passe d'au moins 16 caractères.",
                    ),
                    faq(
                        "À quelle fréquence changer son mot de passe ?",
                        "Le changement périodique est supprimé : on ne change un mot de passe qu'en cas de compromission.",
                    ),
                    faq(
                        "Où stocker ses mots de passe professionnels ?",
                        "Les secrets doivent être stockés dans le coffre-fort d'entreprise 1Password.",
                    ),
                ],
            ),
        ],
    ),
    # --------------------------------------------------------------- 3. incidents
    single(
        doc_id="it-incidents",
        title="Procédure de gestion des incidents",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-12-01",
        tags=["incident", "support", "escalade", "SLA"],
        summary="Niveaux de sévérité, délais de prise en charge et post-mortem.",
        sections=[
            sec(
                "Niveaux de sévérité",
                "Les incidents sont classés de P1 à P4. Un incident P1 (service critique indisponible) doit être pris en charge en "
                "15 minutes et communiqué à la direction sous 30 minutes. Un P4 est traité sous 5 jours ouvrés.",
            ),
            sec(
                "Escalade et post-mortem",
                "Le support est joignable au poste 5000. Tout incident P1 ou P2 fait l'objet d'un post-mortem sans recherche de faute, "
                "publié sous 5 jours ouvrés avec les actions correctives.",
            ),
        ],
        faqs=[
            faq(
                "Quel est le délai de prise en charge d'un incident P1 ?",
                "Un incident P1 doit être pris en charge en 15 minutes et communiqué à la direction sous 30 minutes.",
            ),
            faq(
                "Quand un post-mortem est-il publié ?",
                "Un post-mortem est publié sous 5 jours ouvrés pour tout incident P1 ou P2.",
            ),
        ],
    ),
    # ---------------------------------------------------------------- 4. accès
    single(
        doc_id="it-acces-systemes",
        title="Gestion des accès aux systèmes",
        department=_DEPT,
        confidentiality="confidential",
        owner=_OWNER,
        date="2025-11-05",
        tags=["accès", "privilèges", "revue", "sécurité"],
        summary="Principe du moindre privilège et revue trimestrielle des accès.",
        sections=[
            sec(
                "Demande d'accès",
                "Les accès sont accordés selon le principe du moindre privilège. Une demande doit être créée dans l'outil de tickets "
                "et validée par le manager puis par le propriétaire de l'application.",
            ),
            sec(
                "Revue et comptes privilégiés",
                "Une revue des accès est réalisée chaque trimestre. Les accès non utilisés depuis 90 jours sont suspendus. "
                "Les comptes administrateurs ne doivent jamais être utilisés pour la messagerie ou la navigation quotidienne.",
            ),
        ],
        faqs=[
            faq(
                "À quelle fréquence les accès sont-ils revus ?",
                "Une revue des accès est réalisée chaque trimestre ; les accès inactifs depuis 90 jours sont suspendus.",
            ),
            faq(
                "Qui valide une demande d'accès ?",
                "La demande est validée par le manager puis par le propriétaire de l'application.",
            ),
        ],
    ),
    # -------------------------------------------------------------- 5. phishing
    single(
        doc_id="it-phishing",
        title="Signaler un e-mail de phishing",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-05-12",
        tags=["phishing", "e-mail", "sécurité", "incident"],
        summary="Réflexes et procédure de signalement d'un phishing.",
        sections=[
            sec(
                "Réflexes",
                "Ne cliquez pas sur les liens, n'ouvrez pas les pièces jointes et ne répondez pas. Si vous avez cliqué, déconnectez "
                "l'appareil du réseau et contactez immédiatement le support au poste 5000.",
            ),
            sec(
                "Signalement",
                "Transférez l'e-mail à l'adresse phishing@nova-tech.example en pièce jointe. Le SOC analyse le signalement sous 24 heures "
                "et peut demander la réinitialisation du mot de passe.",
            ),
        ],
        faqs=[
            faq(
                "À quelle adresse signaler un phishing ?",
                "Les e-mails de phishing doivent être transférés à phishing@nova-tech.example.",
            ),
            faq(
                "Que faire si j'ai cliqué sur un lien de phishing ?",
                "Déconnectez immédiatement l'appareil du réseau et contactez le support au poste 5000.",
            ),
        ],
    ),
    # ------------------------------------------------------------- 6. sauvegardes
    single(
        doc_id="it-sauvegardes",
        title="Sauvegardes et restauration",
        department=_DEPT,
        confidentiality="confidential",
        owner=_OWNER,
        date="2025-10-01",
        tags=["sauvegarde", "restauration", "PRA", "données"],
        summary="Règle 3-2-1, rétention et tests de restauration.",
        sections=[
            sec(
                "Stratégie 3-2-1",
                "Les données critiques suivent la règle 3-2-1 : trois copies, deux supports différents et une copie hors site. "
                "Une sauvegarde incrémentale est réalisée chaque jour et une sauvegarde complète chaque dimanche.",
            ),
            sec(
                "Rétention et tests",
                "La rétention est de 35 jours pour les sauvegardes quotidiennes et de 12 mois pour les sauvegardes mensuelles. "
                "Un test de restauration est obligatoire chaque trimestre et documenté par l'équipe infrastructure.",
            ),
        ],
        faqs=[
            faq(
                "Quelle est la rétention des sauvegardes quotidiennes ?",
                "Les sauvegardes quotidiennes sont conservées 35 jours.",
            ),
            faq(
                "À quelle fréquence teste-t-on la restauration ?",
                "Un test de restauration est obligatoire chaque trimestre.",
            ),
        ],
    ),
    # --------------------------------------------------------------- 7. matériel
    single(
        doc_id="it-materiel",
        title="Parc matériel et remplacement",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-04-20",
        tags=["matériel", "ordinateur", "téléphone", "remplacement"],
        summary="Durée de vie du matériel et procédure de remplacement.",
        sections=[
            sec(
                "Durée de vie",
                "Les ordinateurs portables sont renouvelés tous les 4 ans. Les téléphones professionnels sont renouvelés tous les 3 ans "
                "ou en cas de panne irréparable.",
            ),
            sec(
                "Panne et remplacement",
                "En cas de panne bloquante, un appareil de prêt est fourni sous 48 heures ouvrées. La demande se fait via le portail support "
                "avec le numéro d'inventaire de l'appareil.",
            ),
        ],
        faqs=[
            faq(
                "Tous les combien les ordinateurs portables sont-ils renouvelés ?",
                "Les ordinateurs portables sont renouvelés tous les 4 ans.",
            ),
            faq(
                "Sous quel délai obtient-on un appareil de prêt ?",
                "Un appareil de prêt est fourni sous 48 heures ouvrées en cas de panne bloquante.",
            ),
        ],
    ),
    # -------------------------------------------------------------- 8. logiciels
    single(
        doc_id="it-logiciels",
        title="Installation et catalogue logiciels",
        department=_DEPT,
        confidentiality="internal",
        owner=_OWNER,
        date="2025-09-15",
        tags=["logiciels", "installation", "licences", "sécurité"],
        summary="Logiciels autorisés et procédure d'installation.",
        sections=[
            sec(
                "Catalogue et installation",
                "Seuls les logiciels du catalogue interne sont autorisés. Les employés n'ont pas les droits administrateur : "
                "toute installation passe par une demande de ticket traitée sous 10 jours ouvrés.",
            ),
            sec(
                "Logiciels libres et non répertoriés",
                "L'installation d'un logiciel libre nécessite une validation sécurité. Un logiciel non répertorié doit faire l'objet "
                "d'une analyse de risque par l'équipe sécurité avant toute utilisation professionnelle.",
            ),
        ],
        faqs=[
            faq(
                "Puis-je installer un logiciel moi-même ?",
                "Non, les employés n'ont pas les droits administrateur ; toute installation passe par un ticket support.",
            ),
            faq(
                "Quel est le délai de traitement d'une demande d'installation ?",
                "Les demandes d'installation sont traitées sous 10 jours ouvrés.",
            ),
        ],
    ),
    # ------------------------------------------------------------ 9. audit logs
    single(
        doc_id="it-audit-logs",
        title="Journalisation et audit de sécurité",
        department=_DEPT,
        confidentiality="restricted",
        owner=_OWNER,
        date="2025-12-15",
        tags=["logs", "audit", "SIEM", "sécurité", "confidentiel"],
        summary="Conservation des journaux, SIEM et accès aux logs d'audit.",
        sections=[
            sec(
                "Collecte et conservation",
                "Les journaux de sécurité sont centralisés dans le SIEM de l'entreprise. La durée de conservation est de 12 mois, "
                "conformément aux recommandations de l'ANSSI. Les journaux d'accès aux données sensibles sont conservés 18 mois.",
            ),
            sec(
                "Accès et analyse",
                "Seuls les membres de l'équipe sécurité et le RSSI peuvent consulter les journaux bruts. Les alertes critiques sont "
                "examinées sous 1 heure. Toute extraction de journaux doit être justifiée et tracée dans le registre d'audit.",
            ),
        ],
        faqs=[
            faq(
                "Combien de temps les journaux de sécurité sont-ils conservés ?",
                "Les journaux de sécurité sont conservés 12 mois, et les accès aux données sensibles 18 mois.",
            ),
            faq(
                "Qui peut consulter les journaux bruts ?",
                "Seuls les membres de l'équipe sécurité et le RSSI peuvent consulter les journaux bruts.",
            ),
        ],
        secret_terms=["12 mois", "18 mois", "SIEM", "journaux bruts"],
    ),
    # --------------------------------------------------------- 10. architecture
    single(
        doc_id="it-architecture-reseau",
        title="Architecture réseau interne",
        department=_DEPT,
        confidentiality="restricted",
        owner=_OWNER,
        date="2025-11-30",
        tags=["réseau", "VLAN", "pare-feu", "architecture", "confidentiel"],
        summary="Segmentation réseau, plages IP et règles de pare-feu.",
        sections=[
            sec(
                "Segmentation",
                "Le réseau est segmenté en quatre VLAN : bureaux (10.10.0.0/16), serveurs (10.20.0.0/16), invités (10.30.0.0/16) "
                "et administration (10.40.0.0/24). Le VLAN administration est isolé et accessible uniquement par rebond SSH.",
            ),
            sec(
                "Pare-feu et DMZ",
                "La DMZ héberge les services exposés sur 172.16.5.0/24. Le pare-feu applique une politique de refus par défaut. "
                "Les flux entrants sont limités aux ports 443 et 8443 et documentés dans le registre des flux.",
            ),
        ],
        faqs=[
            faq(
                "Quelles sont les plages IP du VLAN administration ?",
                "Le VLAN administration utilise la plage 10.40.0.0/24 et est isolé du reste du réseau.",
            ),
            faq(
                "Quelle est la politique par défaut du pare-feu ?",
                "Le pare-feu applique une politique de refus par défaut.",
            ),
        ],
        secret_terms=["10.10.0.0/16", "10.20.0.0/16", "10.40.0.0/24", "172.16.5.0/24"],
    ),
    # ---------------------------------------------------------------- 11. support
    single(
        doc_id="it-support",
        title="Support informatique : horaires et contacts",
        department=_DEPT,
        confidentiality="public",
        owner=_OWNER,
        date="2025-01-10",
        tags=["support", "helpdesk", "horaires", "contact"],
        summary="Comment contacter le support informatique.",
        sections=[
            sec(
                "Horaires et canaux",
                "Le support informatique est disponible du lundi au vendredi de 8h à 18h. Deux canaux sont proposés : le portail de tickets "
                "et le poste téléphonique 5000 pour les urgences.",
            ),
            sec(
                "Urgences hors horaires",
                "En dehors des horaires, l'astreinte est joignable au 06 00 00 00 00 uniquement pour les incidents P1. "
                "Les demandes non urgentes sont traitées le jour ouvré suivant.",
            ),
        ],
        faqs=[
            faq(
                "Quels sont les horaires du support informatique ?",
                "Le support est disponible du lundi au vendredi de 8h à 18h.",
            ),
            faq(
                "Quel numéro appeler pour une urgence informatique ?",
                "Le poste 5000 est dédié aux urgences pendant les horaires ; l'astreinte P1 est joignable en dehors.",
            ),
        ],
    ),
    # --------------------------------------------------------------- 12. IA usage
    doc(
        doc_id="it-ia-usage",
        title="Usage de l'IA générative au travail",
        department=_DEPT,
        owner=_OWNER,
        tags=["IA", "ChatGPT", "Copilot", "données", "sécurité"],
        versions=[
            version(
                version="1.0",
                status="superseded",
                date="2024-06-01",
                confidentiality="internal",
                summary="Ancienne règle : tous les outils d'IA générative publics étaient interdits.",
                sections=[
                    sec(
                        "Règle",
                        "Tous les outils d'IA générative publics, y compris ChatGPT et Gemini, étaient interdits sur les postes "
                        "professionnels, sans exception.",
                    )
                ],
                faqs=[
                    faq(
                        "Quels outils d'IA étaient autorisés auparavant ?",
                        "L'ancienne règle interdisait tous les outils d'IA générative publics.",
                    )
                ],
            ),
            version(
                version="2.0",
                status="current",
                date="2026-03-01",
                confidentiality="internal",
                summary="Microsoft Copilot est autorisé ; les données confidentielles restent interdites dans les outils publics.",
                sections=[
                    sec(
                        "Outils autorisés",
                        "Microsoft Copilot est l'outil d'IA générative approuvé pour les usages professionnels. Les autres outils publics "
                        "peuvent être utilisés uniquement avec des données publiques ou anonymisées.",
                        "Aucune donnée classée confidentielle ou restricted ne doit être saisie dans un outil d'IA externe.",
                    ),
                    sec(
                        "Gouvernance",
                        "Tout cas d'usage d'IA traitant des données personnelles doit être déclaré au DPO et inscrit au registre des traitements. "
                        "Une revue trimestrielle des usages est organisée par la direction des systèmes d'information.",
                    ),
                ],
                faqs=[
                    faq(
                        "Quel outil d'IA générative est autorisé pour le travail ?",
                        "Microsoft Copilot est l'outil approuvé ; les autres outils publics sont limités aux données publiques ou anonymisées.",
                    ),
                    faq(
                        "Peut-on saisir des données confidentielles dans un outil d'IA externe ?",
                        "Non, aucune donnée confidentielle ou restricted ne doit être saisie dans un outil d'IA externe.",
                    ),
                    faq(
                        "Que faire pour un cas d'usage d'IA avec des données personnelles ?",
                        "Le cas d'usage doit être déclaré au DPO et inscrit au registre des traitements.",
                    ),
                ],
            ),
        ],
    ),
]
