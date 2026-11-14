---
doc_id: it-vpn
title: Procédure de connexion VPN
department: it
confidentiality: internal
allowed_roles:
- employe
- manager
- it
- admin
version: '2.0'
status: current
date: '2026-02-10'
owner: Direction des Systèmes d'Information
tags:
- VPN
- accès distant
- sécurité
- télétravail
summary: Procédure VPN en vigueur avec le client WireGuard.
language: fr
source: synthetic
---

# Procédure de connexion VPN

> Procédure VPN en vigueur avec le client WireGuard.

## Client et installation

Le client VPN officiel est WireGuard. Il est préinstallé sur les ordinateurs portables gérés par l'entreprise et disponible dans le portail logiciels pour les autres appareils autorisés.

La configuration est téléchargée depuis le portail informatique après validation de la double authentification.

## Sessions et sécurité

Les sessions VPN expirent après 24 heures. Le split tunneling est désactivé : tout le trafic professionnel passe par le réseau de l'entreprise. L'authentification utilise une application TOTP, et les SMS ne sont plus acceptés. En cas de perte d'appareil, l'employé doit prévenir le support dans l'heure.
