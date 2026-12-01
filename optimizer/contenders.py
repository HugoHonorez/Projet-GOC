"""Les algorithmes du projet, avec leurs réglages, en un seul endroit : GRASP, la recherche tabou, le recuit simulé et
les deux hybrides GRASP > tabu et GRASP > annealing, plus deux références (identité, recherche aléatoire).

Noms :
- « A > B » : hybride en relais, A reçoit une part du budget, puis B repart de la meilleure solution de A
  (le relais est expliqué dans le notebook 07_hybridization) ;
- « GRASP, descent on f » : GRASP suivi d'une descente échantillonnée sur f à chaque itération (notebook 05_grasp).

Chaque entrée : {"family", "algorithm" (fonction run), "params", "description"}. Un nom et ses paramètres forment la
clé des résultats enregistrés (results/comparison/) : changer un réglage ici fait recalculer cet algorithme.
"""

from .algorithms import grasp, identity, random_search, simulated_annealing, tabu_search
from .hybrid import Hybrid

# Réglages retenus par les notebooks d'étude (05_grasp, 08_tabu_search, 09_grasp_tabu, 10_grasp_annealing).
GRASP_BASE = {"alpha": 0.1, "rcl": "value", "local_search": True, "fitness_patience": 0}
TABU_BASE = {"tabu_tenure": 10, "max_iter": 500, "candidates": 20, "candidate_selection": "surrogate"}
SA_BASE = {"initial_temperature": 0.5, "final_temperature": 0.05, "moves_per_temperature": 30, "cooling": None, "start": "identity"}

# GRASP sur 25 % du budget, puis recherche tabou ; GRASP sur 50 % du budget, puis recuit simulé.
GRASP_TABU = Hybrid("grasp", **GRASP_BASE).then_algorithm("tabu_search", share=0.75, **TABU_BASE).build()
GRASP_ANNEALING = Hybrid("grasp", **GRASP_BASE).then_algorithm("simulated_annealing", share=0.5, final_temperature=0.05, moves_per_temperature=30,
                                                                cooling=None, initial_temperature=0.5).build()


def entry(family, algorithm, params, description):
    return {"family": family, "algorithm": algorithm, "params": params, "description": description}


CONTENDERS = {
    "identity": entry("reference", identity.run, {}, "placement identité (qubit i sur le qubit physique i), réévalué à chaque évaluation"),
    "random search": entry("reference", random_search.run, {}, "placements aléatoires"),
    "GRASP": entry("GRASP", grasp.run, GRASP_BASE, "glouton randomisé (alpha = 0,1) + descente sur C jusqu'à l'optimum local, 1 évaluation par itération"),
    "GRASP, descent on f": entry("GRASP", grasp.run, {**GRASP_BASE, "fitness_patience": 3}, "GRASP + descente échantillonnée sur f (arrêt après 3 échecs)"),
    "tabu search": entry("tabu search", tabu_search.run, TABU_BASE, "équipe + sous-voisinage V' : 20 voisins non tabous choisis par C par itération, durée tabou 10, aspiration"),
    "simulated annealing": entry("simulated annealing", simulated_annealing.run, SA_BASE, "équipe v2 corrigée : voisin adjacent (non orienté), échange si occupé ; T = 0,5 → 0,05 calé sur le budget"),
    "GRASP > tabu": entry("hybrid", *GRASP_TABU, "relais : GRASP sur 25 % du budget, puis recherche tabou depuis la meilleure solution"),
    "GRASP > annealing": entry("hybrid", *GRASP_ANNEALING, "relais : GRASP sur 50 % du budget, puis recuit simulé T = 0,5 → 0,05"),
}


def results_file_name(name):
    """Nom de fichier (sans extension) des résultats d'un algorithme : minuscules, « > » devient « then », « % » devient
    « pct », les autres signes deviennent « _ ». Exemples : « GRASP > tabu » → « grasp_then_tabu » ;
    « GRASP, descent on f » → « grasp_descent_on_f »."""
    text = name.lower().replace(">", " then ").replace("%", " pct")
    return "_".join("".join(ch if ch.isalnum() or ch in "-_" else " " for ch in text).split())


def spec(name):
    """(fonction run, paramètres) d'un algorithme du projet, à donner à run_grid."""
    return CONTENDERS[name]["algorithm"], CONTENDERS[name]["params"]
