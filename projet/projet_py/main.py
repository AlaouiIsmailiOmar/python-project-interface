# -*- coding: utf-8 -*-
"""
main.py : point d'entrée. Crée la fenêtre, applique le thème et gère la navigation entre les vues.
Lancer avec :  python main.py   (ou  flet run main.py  pour le rechargement automatique)
"""
import flet as ft

from config import ETABLISSEMENT, ROLES, FENETRE
from gui.theme import appliquer_theme
from gui.login_view import LoginView
from gui.admin_view import AdminView
from gui.enseignant_view import EnseignantView
from gui.etudiant_view import EtudiantView


class Application:
    def __init__(self, page):
        self.page = page
        self.utilisateur = None   # l'utilisateur connecté (None si personne)

        page.title = f"Gestion des Emplois du Temps - {ETABLISSEMENT['sigle']}"
        page.padding = 0          # les vues occupent tout l'écran
        page.window.width = FENETRE["largeur"]
        page.window.height = FENETRE["hauteur"]
        page.window.min_width = FENETRE["largeur_min"]
        page.window.min_height = FENETRE["hauteur_min"]
        appliquer_theme(page, ft.ThemeMode.LIGHT)

        self.afficher_login()

    def _afficher(self, controle):
        """Navigation : on vide la page puis on affiche la nouvelle vue (un seul endroit)."""
        self.page.clean()
        self.page.add(controle)

    def afficher_login(self):
        self.utilisateur = None
        self._afficher(LoginView(self.page, on_success=self.on_login).construire())

    def on_login(self, utilisateur):
        """Appelé par LoginView après une connexion réussie : choix de la vue selon le rôle."""
        self.utilisateur = utilisateur
        vues = {
            ROLES["ADMIN"]: AdminView,
            ROLES["ENSEIGNANT"]: EnseignantView,
            ROLES["ETUDIANT"]: EtudiantView,
        }
        vue = vues[utilisateur["role"]](self.page, utilisateur, on_logout=self.afficher_login)
        self._afficher(vue.construire())


def main(page: ft.Page):
    Application(page)


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")