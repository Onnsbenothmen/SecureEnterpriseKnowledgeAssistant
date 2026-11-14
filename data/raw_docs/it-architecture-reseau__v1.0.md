---
doc_id: it-architecture-reseau
title: Architecture réseau interne
department: it
confidentiality: restricted
allowed_roles:
- it
- admin
version: '1.0'
status: current
date: '2025-11-30'
owner: Direction des Systèmes d'Information
tags:
- réseau
- VLAN
- pare-feu
- architecture
- confidentiel
summary: Segmentation réseau, plages IP et règles de pare-feu.
language: fr
source: synthetic
---

# Architecture réseau interne

> Segmentation réseau, plages IP et règles de pare-feu.

## Segmentation

Le réseau est segmenté en quatre VLAN : bureaux (10.10.0.0/16), serveurs (10.20.0.0/16), invités (10.30.0.0/16) et administration (10.40.0.0/24). Le VLAN administration est isolé et accessible uniquement par rebond SSH.

## Pare-feu et DMZ

La DMZ héberge les services exposés sur 172.16.5.0/24. Le pare-feu applique une politique de refus par défaut. Les flux entrants sont limités aux ports 443 et 8443 et documentés dans le registre des flux.

## Champ d'application et définitions

Cette politique s'applique à l'ensemble des collaborateurs de NovaTech SARL, quel que soit leur contrat (CDI, CDD, alternance ou stage), ainsi qu'aux prestataires amenés à intervenir pour le compte de l'entreprise. Les dispositions légales ou conventionnelles plus favorables restent applicables.

Les termes utilisés dans ce document ont le sens que leur donne la charte de sécurité de l'information. En cas de contradiction entre plusieurs documents, la version en vigueur la plus récente prévaut après validation par la direction compétente.

## Responsabilités et contrôle

La direction Systèmes d'Information est propriétaire de ce document et garantit sa mise à jour. Les managers veillent à son application au sein de leurs équipes et relaient les évolutions auprès de leurs collaborateurs.

Les Ressources Humaines et la direction juridique peuvent être saisies pour toute question d'interprétation. Le comité de conformité contrôle l'application des dispositions chaque année et peut demander des actions correctives.

## Révision, historique et références

Version 1.0 datée du 2025-11-30, statut en vigueur. Ce document est classé restricted et sa diffusion est limitée aux rôles autorisés. Une revue est réalisée chaque année ou lors de toute évolution majeure.

Les versions antérieures sont conservées pour traçabilité mais ne doivent plus servir de référence opérationnelle. Identifiant de référence : it-architecture-reseau.
