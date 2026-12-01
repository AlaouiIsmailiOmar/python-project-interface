# -*- coding: utf-8 -*-
"""
generation_view.py : écran « Génération automatique » (espace admin).

Déroulement :
  1. l'admin clique sur « Lancer la génération » ;
  2. le générateur tourne dans un THREAD (l'interface reste fluide, avec un indicateur) ;
  3. le rapport s'affiche : résumé + 3 onglets (emploi du temps, conflits, non planifiées) ;
  4. l'admin peut enregistrer le résultat (c'est l'interface qui écrit, jamais le générateur).

Format du rapport :
  {"emploi_du_temps": [séances], "conflits": [{"type", "details", "seances"}],
   "non_planifiees": [{"seance": {...}, "raison": "..."}]}
"""
import flet as ft

from gui import theme
from gui.components import titre_page, carte_stat, confirmer, notifier
from gui.donnees import (charger_json, sauvegarder_json,
                         generer_emploi_du_temps, detecter_conflits)
from gui.grille_edt import VueEmploiDuTemps


def _en_dict(element):
    """Accepte un dictionnaire OU un objet avec to_dict() (classe du Membre 1)."""
    return element.to_dict() if hasattr(element, "to_dict") else element


def _normaliser(rapport):
    """Met le rapport sous forme de dictionnaires simples, quel que soit ce que renvoie le générateur."""
    return {
        "emploi_du_temps": [_en_dict(s) for s in rapport.get("emploi_du_temps", [])],
        "conflits": [{**c, "seances": [_en_dict(s) for s in c.get("seances", [])]}
                     for c in rapport.get("conflits", [])],
        "non_planifiees": [{**n, "seance": _en_dict(n.get("seance", {}))}
                           for n in rapport.get("non_planifiees", [])],
    }


class PageGeneration:
    def __init__(self, page, on_voir_emploi_du_temps):
        self.page = page
        self.on_voir = on_voir_emploi_du_temps
        self.rapport = None

        self.bouton_generer = ft.Button(
            "Lancer la génération", icon=ft.Icons.AUTO_AWESOME, height=48,
            bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY, on_click=self.lancer)
        self.bouton_analyser = ft.OutlinedButton(
            "Analyser l'emploi du temps actuel", icon=ft.Icons.FACT_CHECK_OUTLINED, height=48,
            on_click=self.analyser)
        self.statut = ft.Container()                    # zone « génération en cours »
        self.resultat = ft.Container(expand=True, content=self._etat_initial())

    # ---------- état de l'écran ----------
    def _etat_initial(self):
        return ft.Column(
            expand=True, alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10,
            controls=[
                ft.Icon(ft.Icons.AUTO_AWESOME, size=64, color=ft.Colors.OUTLINE),
                ft.Text("Aucune génération lancée", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("Le générateur place les séances en respectant les salles, les enseignants et les groupes.",
                        color=ft.Colors.ON_SURFACE_VARIANT),
            ])

    def _verrouiller(self, actif, message=""):
        """Pendant le calcul : boutons désactivés + indicateur de progression."""
        self.bouton_generer.disabled = actif
        self.bouton_analyser.disabled = actif
        self.statut.content = ft.Row(spacing=12, controls=[
            ft.ProgressRing(width=22, height=22, stroke_width=3),
            ft.Text(message, color=ft.Colors.ON_SURFACE_VARIANT),
        ]) if actif else None
        self.page.update()

    # ---------- actions ----------
    def lancer(self, e):
        self._verrouiller(True, "Génération en cours...")
        self.page.run_thread(self._executer_generation)     # le calcul se fait HORS du thread de l'interface

    def _executer_generation(self):
        try:
            rapport = _normaliser(generer_emploi_du_temps())
        except Exception as erreur:                         # le générateur ne doit pas faire planter l'app
            self._verrouiller(False)
            notifier(self.page, f"Erreur du générateur : {erreur}", "erreur")
            return
        self._verrouiller(False)
        self._afficher_rapport(rapport, enregistrable=True)

    def analyser(self, e):
        """Détection des conflits sur l'emploi du temps déjà enregistré."""
        seances = charger_json("emplois_du_temps.json")
        rapport = _normaliser({"emploi_du_temps": seances,
                               "conflits": detecter_conflits(seances), "non_planifiees": []})
        self._afficher_rapport(rapport, enregistrable=False)

    def enregistrer(self, e):
        confirmer(self.page, "L'emploi du temps actuel sera remplacé par celui qui vient d'être généré.",
                  self._enregistrer_confirme, titre="Enregistrer l'emploi du temps",
                  texte_bouton="Enregistrer")

    def _enregistrer_confirme(self):
        sauvegarder_json("emplois_du_temps.json", self.rapport["emploi_du_temps"])
        notifier(self.page, "Emploi du temps enregistré", "succes")
        self.on_voir()                                      # on bascule sur la page « Emplois du temps »

    # ---------- affichage du rapport ----------
    def _afficher_rapport(self, rapport, enregistrable):
        self.rapport = rapport
        seances, conflits, non_planifiees = (rapport["emploi_du_temps"], rapport["conflits"],
                                             rapport["non_planifiees"])
        resume = [
            carte_stat("Séances planifiées", len(seances), ft.Icons.EVENT_AVAILABLE_OUTLINED),
            carte_stat("Conflits", len(conflits), ft.Icons.WARNING_AMBER_ROUNDED),
            carte_stat("Non planifiées", len(non_planifiees), ft.Icons.BLOCK),
        ]
        if enregistrable and seances:
            resume.append(ft.Button("Enregistrer cet emploi du temps", icon=ft.Icons.SAVE_OUTLINED,
                                    height=48, bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY,
                                    on_click=self.enregistrer))
        onglets = ft.Tabs(
            length=3, expand=True,
            content=ft.Column(expand=True, spacing=8, controls=[
                ft.TabBar(tabs=[ft.Tab(label=f"Emploi du temps ({len(seances)})"),
                                ft.Tab(label=f"Conflits ({len(conflits)})"),
                                ft.Tab(label=f"Non planifiées ({len(non_planifiees)})")]),
                ft.TabBarView(expand=True, controls=[
                    VueEmploiDuTemps(self.page, seances=seances).construire(),
                    self._onglet_conflits(conflits),
                    self._onglet_non_planifiees(non_planifiees),
                ]),
            ]),
        )
        self.resultat.content = ft.Column(expand=True, spacing=16, controls=[
            ft.Row(wrap=True, spacing=16, run_spacing=12,
                   vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=resume),
            onglets,
        ])
        self.resultat.update()

    def _message_vide(self, icone, texte):
        return ft.Column(
            expand=True, alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10,
            controls=[ft.Icon(icone, size=56, color=theme.SUCCES),
                      ft.Text(texte, size=18, weight=ft.FontWeight.BOLD)])

    def _carte(self, icone, titre, sous_titre, couleur_sous_titre, on_click=None):
        return ft.Container(
            bgcolor=ft.Colors.SURFACE_CONTAINER, border_radius=theme.RAYON, padding=16,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT), on_click=on_click,
            content=ft.Row(spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(icone, color=ft.Colors.ERROR, size=28),
                ft.Column(spacing=2, tight=True, expand=True, controls=[
                    ft.Text(titre, weight=ft.FontWeight.BOLD),
                    ft.Text(sous_titre, color=couleur_sous_titre, size=13)]),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.OUTLINE) if on_click else ft.Container(),
            ]))

    def _onglet_conflits(self, conflits):
        if not conflits:
            return self._message_vide(ft.Icons.CHECK_CIRCLE_OUTLINE, "Aucun conflit détecté")
        return ft.ListView(expand=True, spacing=8, padding=ft.Padding.only(top=12), controls=[
            self._carte(ft.Icons.WARNING_AMBER_ROUNDED, f"Conflit : {c['type']}", c["details"],
                        ft.Colors.ON_SURFACE_VARIANT, on_click=lambda e, c=c: self._details_conflit(c))
            for c in conflits])

    def _onglet_non_planifiees(self, non_planifiees):
        if not non_planifiees:
            return self._message_vide(ft.Icons.CHECK_CIRCLE_OUTLINE, "Toutes les séances ont été planifiées")
        modules = {m["id"]: m["nom"] for m in charger_json("modules.json")}
        groupes = {g["id"]: g["nom"] for g in charger_json("groupes.json")}
        cartes = []
        for n in non_planifiees:
            s = n["seance"]
            titre = (f"{modules.get(s.get('module_id'), s.get('module_id'))} — {s.get('type')} — "
                     f"{groupes.get(s.get('groupe_id'), s.get('groupe_id'))}")
            cartes.append(self._carte(ft.Icons.BLOCK, titre, "Raison : " + n["raison"], ft.Colors.ERROR))
        return ft.ListView(expand=True, spacing=8, padding=ft.Padding.only(top=12), controls=cartes)

    def _resume_seance(self, s):
        modules = {m["id"]: m["nom"] for m in charger_json("modules.json")}
        salles = {x["id"]: x["nom"] for x in charger_json("salles.json")}
        groupes = {g["id"]: g["nom"] for g in charger_json("groupes.json")}
        users = {u["id"]: f"{u['prenom']} {u['nom']}" for u in charger_json("utilisateurs.json")}
        return (f"{modules.get(s['module_id'], s['module_id'])} ({s['type']}) — {s['jour']} "
                f"{s['heure_debut']}-{s['heure_fin']} — salle {salles.get(s['salle_id'], s['salle_id'])} — "
                f"{users.get(s['enseignant_id'], s['enseignant_id'])} — groupe "
                f"{groupes.get(s['groupe_id'], s['groupe_id'])}")

    def _details_conflit(self, conflit):
        """Fenêtre listant les séances concernées par le conflit cliqué."""
        contenu = ft.Column(tight=True, spacing=10, width=520, controls=[
            ft.Text(conflit["details"], color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text("Séances concernées :", weight=ft.FontWeight.BOLD),
            *[ft.Text("• " + self._resume_seance(s)) for s in conflit["seances"]],
        ])
        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text(f"Conflit : {conflit['type']}"), content=contenu,
            actions=[ft.TextButton("Fermer", on_click=lambda e: self.page.pop_dialog())]))

    def construire(self):
        return ft.Column(
            expand=True, spacing=18,
            controls=[
                titre_page("Génération automatique",
                           "Planifiez les séances à partir des affectations pédagogiques"),
                ft.Row(spacing=12, controls=[self.bouton_generer, self.bouton_analyser]),
                self.statut,
                self.resultat,
            ])