# -*- coding: utf-8 -*-
"""
Created on Tue Nov 14 11:08:40 2023

@author: Jérôme
"""

from source import instance_selector, fitness_inner

##-------------------------------------------------------
##     Definition de la fonction objetif à minimiser
##-------------------------------------------------------
def fitness(mapping):
    return fitness_inner(mapping, circuit, backend)

##-------------------------------------------------------
##     Pour choisir une instance: 
##     Modifier instance_num ET RIEN D'AUTRE   
##     La fonction instance_selector revoie n et m
##     ainsi que "backend" et "circuit" qui sont 
##     utiliser dans la fonction objectif (voir fitness) 
##-------------------------------------------------------
instance_num=1     #### Entre 1 et 9 inclue

backend,circuit,n,m = instance_selector(instance_num)

##-------------------------------------------------------
##     A vous de jouer !  
##-------------------------------------------------------

###### Votre code ici

###### A faire : un algorithme d'optimisation qui minimise la fonction fitness,
###### Cette fonction qui accepte en entrée :
###### une liste de n parmi m (n<=m) entiers deux à deux distincts
###### N'oubliez pas d'écrire la solution dans Groupe[numero_du_groupe]_Instance_[instance_num].txt

###### /!\ Attention /!\
###### Il est possible que la ligne 122 de code source.py : qasmfile=f".\Instances\{l.rstrip()}.qasm"
###### crée un problème à l'execution si le chemin n'est pas le bon,
###### en particulier sous Linux. Essayer de la remplacer par
###### qasmfile=f"./Instances/{l.rstrip()}.qasm". Cela devrait résoudre le problème.

import itertools
import time

import numpy as np

GROUPE = "Groupe0"
TIME_LIMIT = 280 # Pas 300 au cas où certaines instructions prennent plus de temps
FINAL_SHARE = 0.15 # Part pour le choix final
RUN_BUDGET = 500 # Eval par exécution
GRASP_SHARE = 0.25 # Part dans le budget de GRASP
ALPHA = 0.1 # Largeur de la RLC
TENURE = 10 # Durée d'une interdiction, 9 itérations
CANDIDATES = 20 # Nouveaux voisins évalués par itération
MAX_ITER = 500 # Maximum d'itérations 
rng = np.random.default_rng(0)

# On calcule 3 choses qui ne coutent rien :

W = np.zeros((n, n))
for instruction in circuit.data:
    if instruction.operation.name != "barrier":
        for a, b in itertools.combinations([circuit.find_bit(q).index for q in instruction.qubits], 2):
            W[a, b] += 1
            W[b, a] += 1

D = np.full((m, m), m)
np.fill_diagonal(D, 0)
for a, b in backend.coupling_map.get_edges():
    D[a, b] = D[b, a] = 1
for k in range(m):
    D = np.minimum(D, D[:, [k]] + D[[k], :])
degree = (D == 1).sum(axis=1)

strength = W.sum(axis=1)
order = [int(np.argmax(strength))]
while len(order) < n:
    rest = [q for q in range(n) if q not in order]
    order.append(max(rest, key=lambda q: (W[q, order].sum(), strength[q])))

# C
def distance_cost(s):
    return (W * (D[np.ix_(s, s)] - 1)).sum() / 2


class Stop(Exception):
    pass

# f(s)
def evaluate(s):
    global used, run_best
    if used >= limit or time.time() >= deadline:
        raise Stop
    cost = fitness([int(u) for u in s])
    used += 1
    if cost < run_best[0]:
        run_best = (cost, [int(u) for u in s])
    return cost

# Construction d'un placement
def construct():
    s = np.full(n, -1)
    for q in order:
        free = np.setdiff1d(np.arange(m), s)
        p = np.flatnonzero((W[q] > 0) & (s >= 0))
        g = (D[np.ix_(free, s[p])] - 1) @ W[q, p] if p.size else degree.max() - degree[free]
        s[q] = rng.choice(free[g <= g.min() + ALPHA * (g.max() - g.min()) + 1e-9])
    return s

# Amélioration "gratuite" en utilisant C
def local_search_on_c(s):
    while True:
        free = np.setdiff1d(np.arange(m), s)
        A = W @ D[s]
        current = A[np.arange(n), s]
        B = A[:, s]
        swaps = B + B.T - current[:, None] - current[None, :] + 2 * W * D[np.ix_(s, s)]
        np.fill_diagonal(swaps, np.inf)
        moves = A[:, free] - current[:, None] if free.size else np.full((n, 1), np.inf)
        if min(swaps.min(), moves.min()) >= -1e-9:
            return [int(u) for u in s]
        if swaps.min() <= moves.min():
            a, b = np.unravel_index(swaps.argmin(), swaps.shape)
            s[a], s[b] = s[b], s[a]
        else:
            i, k = np.unravel_index(moves.argmin(), moves.shape)
            s[i] = free[k]

# Algo GRASP
def grasp():
    seen, skips = set(), 0
    while True:
        s = local_search_on_c(construct())
        if tuple(s) in seen and skips < 50:
            skips += 1
            continue
        seen.add(tuple(s))
        skips = 0
        evaluate(s)

#  Mouvements pour le la recherche tabou = générer voisin
def moves(s):
    free = [u for u in range(m) if u not in s]
    result = []
    for i, j in itertools.combinations(range(n), 2):
        v = list(s)
        v[i], v[j] = v[j], v[i]
        result.append(([(i, s[i]), (j, s[j])], v))
    for i in range(n):
        for u in free:
            v = list(s)
            v[i] = u
            result.append(([(i, s[i])], v))
    return result

# Algo de la recherche tabou
def tabu_search(start):
    memory, tabu = {}, {}

    # évaluer
    def f(s):
        if tuple(s) not in memory:
            memory[tuple(s)] = evaluate(s)
        return memory[tuple(s)]

    # taboue
    def is_tabu(left, v, iteration):
        return any(tabu.get((i, v[i]), -1) > iteration for i, _ in left)

    current = list(start)
    best_cost = f(current)
    for iteration in range(MAX_ITER):
        known = [(left, v) for left, v in moves(current) if tuple(v) in memory]
        fresh = [(left, v) for left, v in moves(current) if tuple(v) not in memory and not is_tabu(left, v, iteration)]
        fresh = sorted(fresh, key=lambda move: distance_cost(move[1]))[:CANDIDATES]
        chosen = None
        for left, v in sorted(fresh + known, key=lambda move: distance_cost(move[1])):
            cost = f(v)
            if is_tabu(left, v, iteration) and cost >= best_cost:
                continue
            if chosen is None or cost < chosen[0]:
                chosen = (cost, v, left)
        if chosen is None:
            continue
        cost, current, left = chosen
        for attribute in left:
            tabu[attribute] = iteration + TENURE
        best_cost = min(best_cost, cost)

# Enchainement logique GRASP -> recherche tabou
def run():
    global used, limit, run_best
    used, run_best = 0, (np.inf, None)
    limit = GRASP_SHARE * RUN_BUDGET
    try:
        grasp()
    except Stop:
        pass
    limit = RUN_BUDGET
    if run_best[1] is not None:
        try:
            tabu_search(run_best[1])
        except Stop:
            pass
    return run_best[1]


start = time.time()
deadline = start + (1 - FINAL_SHARE) * TIME_LIMIT
results = []
while time.time() < deadline:
    s = run()
    if s is not None:
        results.append(tuple(s))

checks = {s: [] for s in results}

# On cherche le meilleur placement
def race(candidates, target):
    while time.time() < start + TIME_LIMIT and min(len(checks[s]) for s in candidates) < target:
        for s in candidates:
            if len(checks[s]) < target:
                checks[s].append(fitness(list(s)))


def mean(s):
    return np.mean(checks[s]) if checks[s] else np.inf


race(list(checks), 10)
finalists = sorted(checks, key=mean)[:5]
race(finalists, 30)
best = min(finalists, key=mean)
if not checks[best]:
    checks[best].append(fitness(list(best)))

# Ecriture du fichier
with open(f"{GROUPE}_Challenge_{instance_num}.txt", "w") as file:
    file.write(" ".join(map(str, best)) + f" {int(np.median(checks[best]))}\n")
print(f"Instance {instance_num}: {list(best)}, mean cost {np.mean(checks[best]):.2f}, {len(results)} runs")
