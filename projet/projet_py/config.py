# -*- coding: utf-8 -*-
"""
config.py : réglages propres à l'établissement.
Pour adapter l'application à une autre faculté / école, on modifie UNIQUEMENT ce fichier.
"""

ETABLISSEMENT = {
    "sigle": "FSTT",
    "nom": "Faculté des Sciences et Techniques de Tanger",
    "slogan": "Gestion intelligente des emplois du temps",
    "logo": None,   # exemple : "logo.png" (fichier placé dans le dossier assets/)
}

# Valeurs possibles du champ "role" dans utilisateurs.json (à garder identiques chez tous les membres)
ROLES = {
    "ADMIN": "admin",
    "ENSEIGNANT": "enseignant",
    "ETUDIANT": "etudiant",
}

FENETRE = {"largeur": 1280, "hauteur": 780, "largeur_min": 1000, "hauteur_min": 650}

# Affiche les comptes de test sur l'écran de connexion (mettre False pour la soutenance finale)
AFFICHER_COMPTES_DEMO = True

# --- Calendrier de l'établissement (modifiable : la grille s'adapte automatiquement) ---
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"]

# Créneaux horaires : (heure de début, heure de fin)
CRENEAUX = [("08:30", "10:30"), ("10:45", "12:45"), ("14:30", "16:30"), ("16:45", "18:45")]

# Types de séance
TYPES_SEANCE = ["CM", "TD", "TP"]

# Statuts d'une demande de réservation (valeurs stockées dans reservations.json)
STATUTS = {"EN_ATTENTE": "en_attente", "ACCEPTEE": "acceptee", "REFUSEE": "refusee"}

# Un créneau est « surchargé » si au moins ce pourcentage des salles y est occupé (0.8 = 80 %)
SEUIL_SURCHARGE = 0.8