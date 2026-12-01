# -*- coding: utf-8 -*-
"""
disponibilites.py : règles de disponibilité des salles, réservations et indisponibilités.
AUCUN widget ici : ce sont des fonctions « métier » appelées par les vues.
(À déplacer dans services/ si l'équipe le souhaite : elles ne dépendent pas de l'interface.)
Toutes les lectures/écritures passent par donnees.py (donc par le JSONManager).
"""
import datetime

from config import CRENEAUX, STATUTS
from gui.donnees import (charger_json, ajouter_element, modifier_element,
                         supprimer_element, rechercher_par_id)

NOMS_JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


# ---------- petits utilitaires ----------
def libelles_creneaux():
    """['08:30 - 10:30', '10:45 - 12:45', ...] pour les listes déroulantes."""
    return [f"{debut} - {fin}" for debut, fin in CRENEAUX]


def decouper_creneau(libelle):
    """'08:30 - 10:30' -> ('08:30', '10:30')"""
    debut, fin = libelle.split(" - ")
    return debut, fin


def jour_de_date(date_iso):
    """'2026-12-03' -> 'Jeudi'"""
    return NOMS_JOURS[datetime.date.fromisoformat(date_iso).weekday()]


def prochain_id(fichier, prefixe):
    """Identifiant suivant : R001, R002, ... (préfixe + numéro)."""
    numeros = [int(str(e["id"])[len(prefixe):]) for e in charger_json(fichier)
               if str(e["id"])[len(prefixe):].isdigit()]
    return f"{prefixe}{(max(numeros) if numeros else 0) + 1:03d}"


# ---------- salles libres ----------
def salle_est_libre(salle_id, date_iso, heure_debut, ignorer_reservation_id=None):
    """Une salle est libre si aucune séance du planning (ce jour de la semaine, à cette heure)
    ni aucune réservation ACCEPTÉE (à cette date, à cette heure) ne l'occupe."""
    jour = jour_de_date(date_iso)
    for s in charger_json("emplois_du_temps.json"):
        if s["salle_id"] == salle_id and s["jour"] == jour and s["heure_debut"] == heure_debut:
            return False
    for r in charger_json("reservations.json"):
        if (r["id"] != ignorer_reservation_id and r["statut"] == STATUTS["ACCEPTEE"]
                and r["salle_id"] == salle_id and r["date"] == date_iso
                and r["heure_debut"] == heure_debut):
            return False
    return True


def salles_libres(date_iso, heure_debut, capacite_min=0, equipement=None):
    """Salles libres répondant aux critères, de la plus petite à la plus grande."""
    resultat = []
    for salle in charger_json("salles.json"):
        if salle["capacite"] < capacite_min:
            continue
        if equipement and equipement not in salle.get("equipements", []):
            continue
        if salle_est_libre(salle["id"], date_iso, heure_debut):
            resultat.append(salle)
    return sorted(resultat, key=lambda s: s["capacite"])


def tous_les_equipements():
    """Liste triée de tous les équipements existants (pour le filtre de recherche)."""
    return sorted({e for s in charger_json("salles.json") for e in s.get("equipements", [])})


# ---------- réservations ----------
def creer_reservation(enseignant_id, salle_id, date_iso, creneau, motif):
    """Crée une demande « en attente ». Retourne (succès, message)."""
    debut, fin = decouper_creneau(creneau)
    if not salle_est_libre(salle_id, date_iso, debut):
        return False, "Cette salle n'est pas libre à cette date et sur ce créneau"
    ajouter_element("reservations.json", {
        "id": prochain_id("reservations.json", "R"), "enseignant_id": enseignant_id,
        "salle_id": salle_id, "date": date_iso, "heure_debut": debut, "heure_fin": fin,
        "motif": motif, "statut": STATUTS["EN_ATTENTE"],
    })
    return True, "Demande envoyée à l'administration"


def changer_statut_reservation(reservation_id, nouveau_statut):
    """Accepte ou refuse. Avant d'accepter, on revérifie que la salle est toujours libre."""
    reservation = rechercher_par_id("reservations.json", reservation_id)
    if reservation is None:
        return False, "Réservation introuvable"
    if nouveau_statut == STATUTS["ACCEPTEE"] and not salle_est_libre(
            reservation["salle_id"], reservation["date"], reservation["heure_debut"],
            ignorer_reservation_id=reservation_id):
        return False, "Impossible d'accepter : la salle n'est plus libre à ce créneau"
    reservation["statut"] = nouveau_statut
    modifier_element("reservations.json", reservation_id, reservation)
    return True, "Réservation acceptée" if nouveau_statut == STATUTS["ACCEPTEE"] else "Réservation refusée"


def supprimer_reservation(reservation_id):
    supprimer_element("reservations.json", reservation_id)


# ---------- indisponibilités des enseignants ----------
def creer_indisponibilite(enseignant_id, date_iso, creneau, motif):
    """Retourne (succès, message, avertissement). Avertissement = True si une séance est impactée."""
    debut, fin = decouper_creneau(creneau)
    jour = jour_de_date(date_iso)
    for i in charger_json("indisponibilites.json"):
        if i["enseignant_id"] == enseignant_id and i["date"] == date_iso and i["heure_debut"] == debut:
            return False, "Cette indisponibilité est déjà signalée", False
    ajouter_element("indisponibilites.json", {
        "id": prochain_id("indisponibilites.json", "D"), "enseignant_id": enseignant_id,
        "date": date_iso, "jour": jour, "heure_debut": debut, "heure_fin": fin, "motif": motif,
    })
    touchees = [s for s in charger_json("emplois_du_temps.json")
                if s["enseignant_id"] == enseignant_id and s["jour"] == jour and s["heure_debut"] == debut]
    if touchees:
        return True, (f"Indisponibilité enregistrée. Attention : {len(touchees)} séance(s) prévue(s) "
                      f"le {jour} à {debut} devront être réajustées"), True
    return True, "Indisponibilité enregistrée", False


def supprimer_indisponibilite(indisponibilite_id):
    supprimer_element("indisponibilites.json", indisponibilite_id)