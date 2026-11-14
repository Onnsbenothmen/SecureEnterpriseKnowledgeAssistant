---
doc_id: fin-facturation
title: Facturation clients
department: finance
confidentiality: internal
allowed_roles:
- manager
- finance
- admin
version: '1.0'
status: current
date: '2025-07-01'
owner: Direction Financière
tags:
- facturation
- client
- paiement
- comptabilité
summary: Règles d'émission des factures et relances.
language: fr
source: synthetic
---

# Facturation clients

> Règles d'émission des factures et relances.

## Émission

Chaque facture porte un numéro séquentiel unique. Les factures sont émises le dernier jour ouvré du mois et envoyées au client sous 48 heures.

## Paiement et relances

Le délai de paiement standard est de 30 jours. Une relance est envoyée à J+5 après l'échéance, puis une mise en demeure à J+30. Des pénalités de retard de 10 pour cent par an s'appliquent.
