"""Recuit simulé (code de l'équipe, version 2 du 25/11/2026, corrigée et adaptée au budget).

Algorithme :
- départ : placement identité [0, 1, ..., n-1] (choix de l'équipe) ou aléatoire (`start`) ;
- voisin : un qubit logique `base` tiré uniformément ; le candidat est un voisin sur la puce de son qubit physique ;
  si ce qubit est occupé, les deux qubits logiques échangent leurs places (sinon, simple déplacement) ;
- acceptation de Metropolis : diff ≤ 0, ou avec la probabilité exp(-diff / T) ;
- paliers de `moves_per_temperature` voisins, refroidissement géométrique T ← cooling × T de T0 à Tf.

Modifications par rapport au code de l'équipe, et pourquoi :
1. voisins **non orientés** sur la puce : `coupling_map.neighbors(u)` ne renvoyait que les successeurs dans le graphe
   orienté ; sur la puce de 16 qubits, certains qubits n'en ont aucun (tirage perdu, qubit logique bloqué) ;
2. `base` uniforme parmi les n qubits logiques : le test d'origine `base in sol_actuel` comparait un indice logique
   aux qubits physiques et ne laissait bouger qu'une partie des qubits ;
3. refroidissement **calé sur le budget** (`cooling=None`) : le facteur est choisi pour aller de T0 à Tf en exactement
   B évaluations, cooling = (Tf / T0)^(L / (R - 1)), R = évaluations restantes (B au départ, moins en relais). Le réglage d'origine (T = 20, facteur 0,95) demande 3 510
   évaluations : avec B = 200, la recherche s'arrêtait à T ≈ 14, où presque toute détérioration est acceptée ;
4. T0 = 0,5 au lieu de 20 : meilleur réglage de l'étude (instances 1, 3, 7, 9 ; rang 2,2 contre 4,8 pour le réglage
   d'origine). Le départ identité de l'équipe est gardé : un départ aléatoire est nettement moins bon ;
5. voisins triés (Qiskit les renvoyait dans un ordre variable : exécutions non reproductibles), `random` initialisé
   par la graine, budget d'évaluations du framework.
La version 1 de l'équipe (voisin pris autour du qubit physique d'indice `base`) n'est plus utilisée : la version 2
la remplace et corrige son erreur principale.

Hybridation (optimizer/hybrid) : hooks « solution » sur chaque voisin, hooks « itération » sur la solution courante
à la fin de chaque palier ; initial_mapping remplace le départ.
"""

import math

from ..hybrid.hooks import improve_iteration, improve_solution, normalized
from ..randomness import python_random

name = "simulated_annealing"


def undirected_neighbours(instance):
    """Voisins de chaque qubit physique dans le graphe non orienté de la puce (listes triées)."""
    neighbours = [set() for _ in range(instance.m)]
    for a, b in instance.edges:
        neighbours[a].add(b)
        neighbours[b].add(a)
    return [sorted(v) for v in neighbours]


def neighbour_choice(problem, current, random, adjacency):
    """`choix_voisin` corrigé : (voisins sur la puce du qubit physique de base, base), base uniforme."""
    base = random.randrange(problem.n)
    return list(adjacency[current[base]]), base


def run(problem, rng, initial_temperature=0.5, final_temperature=0.05, moves_per_temperature=30, cooling=None, start="identity",
        hooks=None, initial_mapping=None):
    """Exécute le recuit simulé.

    Paramètres :
    - initial_temperature T0, final_temperature Tf, moves_per_temperature L (30, comme l'équipe) ;
    - cooling : facteur de refroidissement ; None = calé sur le budget pour atteindre Tf à la fin (0,95 sans budget) ;
    - start : "identity" (équipe) ou "random" ;
    - hooks, initial_mapping : hybridation.
    Renvoie (meilleur placement, meilleur coût).
    """
    random = python_random(rng)
    hooks = normalized(hooks)
    n, m = problem.n, problem.m
    adjacency = undirected_neighbours(problem.instance)
    if cooling is None:
        # Évaluations restantes (et non le budget total) : en relais, le recuit démarre après une autre étape.
        levels = (problem.remaining - 1) / moves_per_temperature if problem.budget else None
        cooling = (final_temperature / initial_temperature) ** (1 / max(levels, 1)) if levels else 0.95
    trace = problem.trace
    trace.update({"temperatures": [], "cooling": cooling})

    current = list(range(n)) if start == "identity" else random.sample(range(m), n)
    if initial_mapping is not None:
        current = [int(u) for u in initial_mapping]

    current_cost = problem.fitness(current)
    best, best_cost = current, current_cost
    T = initial_temperature
    while T > final_temperature * (1 - 1e-9):
        accepted = uphill = 0
        for _ in range(moves_per_temperature):
            neighbours, base = neighbour_choice(problem, current, random, adjacency)
            neighbour = random.choice(neighbours)
            candidate = current.copy()
            for i in range(len(candidate)):
                if candidate[i] == neighbour:
                    candidate[i] = candidate[base]
            candidate[base] = neighbour
            if hooks["solution"]:
                candidate = improve_solution(problem, candidate, hooks, rng)
            candidate_cost = problem.fitness(candidate)
            diff = candidate_cost - current_cost
            # Critère de Metropolis.
            if diff <= 0 or random.random() < math.exp(-diff / T):
                accepted += 1
                uphill += diff > 0
                current, current_cost = candidate, candidate_cost
                if current_cost < best_cost:
                    best, best_cost = current, current_cost
        if hooks["iteration"]:
            current, current_cost = improve_iteration(problem, current, current_cost, hooks, rng)
            if current_cost < best_cost:
                best, best_cost = current, current_cost
        trace["temperatures"].append({"temperature": T, "evaluations": problem.evaluations, "accepted": accepted,
                                      "uphill_accepted": int(uphill), "current_cost": int(current_cost), "best_cost": int(best_cost)})
        T *= cooling
    return best, best_cost


def annealing_walk(problem, rng, start, start_cost=None, moves=10, initial_temperature=0.5, final_temperature=0.05):
    """Recuit court, brique d'hybridation (`short_annealing` dans optimizer/hybrid/improvers.py).

    `moves` voisins (même voisinage que `run`), température abaissée à chaque voisin de T0 à Tf. Ne touche pas à
    problem.trace. Coût : `moves` évaluations (+1 si le coût du départ est inconnu). Renvoie (meilleur placement, coût).
    """
    random = python_random(rng)
    adjacency = undirected_neighbours(problem.instance)
    current = [int(u) for u in start]
    current_cost = problem.fitness(current) if start_cost is None else start_cost
    best, best_cost = current, current_cost
    cooling = (final_temperature / initial_temperature) ** (1 / max(moves - 1, 1))
    T = initial_temperature
    for _ in range(moves):
        neighbours, base = neighbour_choice(problem, current, random, adjacency)
        neighbour = random.choice(neighbours)
        candidate = current.copy()
        for i in range(len(candidate)):
            if candidate[i] == neighbour:
                candidate[i] = candidate[base]
        candidate[base] = neighbour
        candidate_cost = problem.fitness(candidate)
        diff = candidate_cost - current_cost
        if diff <= 0 or random.random() < math.exp(-diff / T):
            current, current_cost = candidate, candidate_cost
            if current_cost < best_cost:
                best, best_cost = current, current_cost
        T *= cooling
    return best, best_cost
