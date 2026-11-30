"""Briques d'amélioration réutilisables pour l'hybridation (recherches locales).

Une brique est une fonction `improver(problem, mapping, cost, rng, **params) -> (mapping, cost)` :
- `mapping` : le placement à améliorer ; `cost` : sa fitness si elle est connue, sinon None ;
- elle renvoie le placement amélioré et sa fitness (None si elle n'a pas été évaluée).
Les briques sur C sont gratuites ; les briques sur f consomment des évaluations (et peuvent déclencher BudgetExhausted).
Elles sont désignées par leur nom dans IMPROVERS, ce qui rend les hybrides décrits par de simples dictionnaires
(sérialisables en JSON, utilisables par run_grid en parallèle et par le cache des notebooks).
"""

import math

import numpy as np

from ..construction import interaction_weights
from ..fitness_local_search import FitnessLocalSearch
from ..local_search import surrogate_descent as random_surrogate_descent
from ..local_search import surrogate_local_optimum as exact_surrogate_local_optimum
from ..local_search import surrogate_move_deltas
from ..representation import from_mapping, random_swap_indices, swap, to_mapping


def surrogate_local_optimum(problem, mapping, cost, rng, max_steps=10_000):
    """Descente « meilleure amélioration » sur C jusqu'à un optimum local exact (gratuite)."""
    instance = problem.instance
    permutation, _ = exact_surrogate_local_optimum(instance, interaction_weights(instance), from_mapping(mapping, instance.m), max_steps)
    improved = to_mapping(permutation, instance.n)
    # Le coût connu reste valable seulement si le placement n'a pas changé.
    return improved, cost if improved == list(mapping) else None


def surrogate_descent(problem, mapping, cost, rng, steps=200):
    """`steps` essais de transpositions aléatoires, acceptés si C ne augmente pas (gratuite)."""
    instance = problem.instance
    permutation = random_surrogate_descent(instance, from_mapping(mapping, instance.m), steps, rng)
    improved = to_mapping(permutation, instance.n)
    return improved, cost if improved == list(mapping) else None


def fitness_descent(problem, mapping, cost, rng, patience=3, neighbours=20):
    """Descente échantillonnée sur f : à chaque pas, `neighbours` voisins tirés, le meilleur selon C est évalué,
    et on s'y déplace s'il améliore f ; arrêt après `patience` échecs consécutifs. Coûte des évaluations."""
    if cost is None:
        cost = problem.fitness(mapping)
    current = from_mapping(mapping, problem.m)
    failures = 0
    while failures < patience:
        pool = [swap(current, *random_swap_indices(problem.n, problem.m, rng)) for _ in range(neighbours)]
        candidate = min(pool, key=problem.surrogate_of)
        candidate_cost = problem.fitness_of(candidate)
        if candidate_cost < cost:
            current, cost, failures = candidate, candidate_cost, 0
        else:
            failures += 1
    return to_mapping(current, problem.n), cost


##-------------------------------------------------------
##  Recherche locale sur f, en briques d'hybridation
##  Partie << recherche locale >> du projet (ccl04).
##  (Recherche_locale.py : `descente` et `VND`, via optimizer/fitness_local_search.py)
##-------------------------------------------------------


class _EvaluationLimit(Exception):
    """Levée en interne quand une brique a consommé la part d'évaluations qui lui était allouée."""


def _bounded_fitness(problem, max_evaluations):
    """`problem.fitness` borné à `max_evaluations` appels, avec mémoire du meilleur placement vu.

    Renvoie (fonction, état). La fonction lève `_EvaluationLimit` au-delà de la part allouée ;
    `état` garde le meilleur placement rencontré pendant la brique, pour pouvoir le rendre
    si la part est épuisée en cours de descente. `BudgetExhausted` (fin du budget global)
    n'est pas interceptée : elle remonte et arrête l'algorithme, comme partout ailleurs.
    """
    state = {"remaining": math.inf if max_evaluations is None else int(max_evaluations), "mapping": None, "cost": math.inf}

    def fitness(mapping):
        if state["remaining"] <= 0:
            raise _EvaluationLimit
        state["remaining"] -= 1
        cost = problem.fitness(mapping)
        if cost < state["cost"]:
            state["mapping"], state["cost"] = list(mapping), cost
        return cost

    return fitness, state


def _recherche_locale(problem, mapping, rng, method, max_evaluations):
    """Applique `descent` ou `vnd` à un placement. Consomme des évaluations.

    Les deux fonctions d'origine réévaluent toujours leur point de départ (comportement conservé),
    donc la brique coûte au moins une évaluation même si le placement est déjà un optimum local.
    """
    search = getattr(FitnessLocalSearch(rng), method)
    fitness, state = _bounded_fitness(problem, max_evaluations)
    try:
        # end = +inf : c'est la part d'évaluations, et non le temps, qui borne la brique.
        return search(list(mapping), fitness, problem.m, math.inf)
    except _EvaluationLimit:
        # Part épuisée en cours de descente : on rend le meilleur placement vu pendant la brique.
        if state["mapping"] is None:
            return list(mapping), None
        return state["mapping"], state["cost"]


def ccl04_descente(problem, mapping, cost, rng, max_evaluations=200):
    """`descente` de Recherche_locale.py : première amélioration sur le voisinage complet mélangé (échanges + déplacements).

    `max_evaluations` borne la descente : sans borne, une seule descente consomme 250 à 400 évaluations
    et dévore le budget d'une construction quand la brique est branchée sur chaque solution candidate.
    """
    return _recherche_locale(problem, mapping, rng, "descent", max_evaluations)


def ccl04_vnd(problem, mapping, cost, rng, max_evaluations=200):
    """`VND` de Recherche_locale.py : voisinages alternés, du plus petit au plus grand, retour au premier après amélioration.

    Même borne que `ccl04_descente` (voir son commentaire).
    """
    return _recherche_locale(problem, mapping, rng, "vnd", max_evaluations)


##-------------------------------------------------------
##  Descente avec arret sur stagnation (ccl04)
##-------------------------------------------------------
##
##  Deux reglages ajoutes a la descente d'origine, independants l'un de l'autre :
##
##  1. `patience` : la descente s'arrete apres `patience` tours consecutifs sans amelioration,
##     au lieu de parcourir tout le voisinage pour prouver qu'elle est a un optimum local.
##     C'est le gros poste d'economie. Un tour vaut `tour` evaluations (n par defaut). Prouver
##     l'optimalite locale coute un voisinage entier (114 evaluations sur l'instance 1, 350 sur
##     l'instance 9) pour une information dont on ne fait rien : ce qu'on rend a l'examen est un
##     placement et son cout, pas un certificat. Avec patience=2 et tour=n, ce constat est borne
##     a 2n evaluations (24 et 50).
##
##  2. `ordre` : l'ordre dans lequel les voisins sont evalues.
##     - "surrogate" : par cout de distance croissant (`surrogate_move_deltas` les calcule tous
##       d'un coup, en quelques microsecondes, donc l'ordre est gratuit) ;
##     - "hasard" : melange, comme la descente d'origine.
##     L'ordre ne change pas le resultat d'une descente complete (meme optimum local atteignable),
##     seulement le nombre d'evaluations pour y arriver ; combine a `patience`, il change aussi
##     ou la descente s'arrete. Mesure sur l'instance 1 : l'ordre par cout de distance trouve une
##     amelioration en 1 evaluation au depart d'un optimum local de C, mais en 15 apres quelques
##     pas sur f (contre 8 en moyenne pour le melange). Il aide au debut de la descente et devient
##     inutile au fond : passe l'optimum local de C, les ameliorations restantes sont des effets de
##     routage, que le cout de distance ne voit pas par construction. D'ou le reglage, et le banc
##     d'essai pour trancher.
##
##  Rien de tout ceci ne touche `descente` ni `VND` d'origine (optimizer/fitness_local_search.py) :
##  les briques `ccl04_descente` et `ccl04_vnd` restent les temoins exacts.


def _voisins_ordonnes(problem, placement, ordre, rng):
    """Les voisins de `placement` (echanges puis deplacements), dans l'ordre d'evaluation choisi.

    "surrogate" : cout de distance croissant, calcule pour tout le voisinage d'un coup (gratuit).
    "hasard" : melange, comme la descente d'origine.
    """
    instance = problem.instance
    n, m = problem.n, problem.m
    permutation = np.array(from_mapping(placement, m))
    if ordre == "surrogate":
        swaps, moves = surrogate_move_deltas(instance, interaction_weights(instance), permutation)
        voisins = []
        for a in range(n):
            for b in range(a + 1, n):
                voisins.append((float(swaps[a, b]), a, b))
            for j in range(moves.shape[1]):
                voisins.append((float(moves[a, j]), a, n + j))
        voisins.sort(key=lambda v: v[0])
    elif ordre == "hasard":
        voisins = [(0.0, a, b) for a in range(n) for b in range(a + 1, n)]
        voisins += [(0.0, a, n + j) for a in range(n) for j in range(m - n)]
        rng.shuffle(voisins)
    else:
        raise ValueError(f"ordre inconnu : {ordre!r} (attendu 'surrogate' ou 'hasard')")
    # (a, b) sont des positions dans la permutation : echanger les deux cases couvre les deux
    # voisinages a la fois (b < n : echange de deux qubits logiques ; b >= n : deplacement vers un libre).
    sortie = []
    for _, a, b in voisins:
        v = permutation.copy()
        v[a], v[b] = v[b], v[a]
        sortie.append(to_mapping(v, n))
    return sortie


def ccl04_descente_cap(problem, mapping, cost, rng, patience=2, tour=None, ordre="surrogate", max_evaluations=200):
    """`descente` avec arret sur stagnation : premiere amelioration, mais on abandonne le voisinage
    courant apres `patience` tours de `tour` evaluations sans amelioration (voir le commentaire du bloc).

    `tour` vaut n par defaut. `patience=None` desactive l'arret : la brique redevient la descente
    d'origine, a l'ordre d'evaluation pres.
    """
    fitness, state = _bounded_fitness(problem, max_evaluations)
    taille = problem.n if tour is None else int(tour)
    courant = list(mapping)
    try:
        cout = fitness(courant) if cost is None else cost
        amelioration = True
        while amelioration:
            amelioration = False
            echecs = 0  # evaluations consecutives sans amelioration, depuis le dernier deplacement
            for v in _voisins_ordonnes(problem, courant, ordre, rng):
                if fitness(v) < cout:
                    # Premiere amelioration : on s'y deplace et on repart d'un voisinage neuf.
                    cout = state["cost"]
                    courant, amelioration = v, True
                    break
                echecs += 1
                # Arret sur stagnation : `patience` tours pleins sans la moindre amelioration.
                if patience is not None and echecs >= patience * taille:
                    break
        return courant, cout
    except _EvaluationLimit:
        # Part epuisee en cours de descente : on rend le meilleur placement vu pendant la brique.
        if state["mapping"] is None:
            return list(mapping), None
        return state["mapping"], state["cost"]


# Nom -> brique. Pour ajouter une brique : écrire la fonction ci-dessus et l'enregistrer ici.
IMPROVERS = {
    "surrogate_local_optimum": surrogate_local_optimum,
    "surrogate_descent": surrogate_descent,
    "fitness_descent": fitness_descent,
    "ccl04_descente": ccl04_descente,
    "ccl04_vnd": ccl04_vnd,
    "ccl04_descente_cap": ccl04_descente_cap,
}
