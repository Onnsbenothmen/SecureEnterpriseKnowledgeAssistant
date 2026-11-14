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
