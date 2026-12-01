# -*- coding: utf-8 -*-
"""
donnees.py : UNIQUE point d'accès aux données et au générateur pour toute la partie graphique.
Si les modules des autres membres existent, on les utilise ; sinon on prend les versions de test.
Les vues importent toujours d'ici : le jour où le vrai module arrive, rien d'autre à changer.
"""
# --- Données (Membre 3) ---
try:
    from services.json_manager import (charger_json, sauvegarder_json, ajouter_element,
                                       modifier_element, supprimer_element, rechercher_par_id)
except ImportError:
    from gui.mock_data import (charger_json, sauvegarder_json, ajouter_element,
                               modifier_element, supprimer_element, rechercher_par_id)

# --- Générateur (Membre 4) ---
try:
    from services.generator import generer_emploi_du_temps, detecter_conflits
except ImportError:
    from gui.generateur_factice import generer_emploi_du_temps, detecter_conflits