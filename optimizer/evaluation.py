"""Évaluation objective des solutions : réévaluations hors budget, avec un cache commun à tous les notebooks.

Pourquoi : la fitness est bruitée, f(s) = F(s) + ε. Le meilleur coût observé pendant une recherche est biaisé vers le
bas (malédiction du vainqueur, docs/theory/00_problem_and_graphs.md) : E[min_k f(s_k)] ≤ min_k F(s_k). Un algorithme qui évalue
beaucoup de solutions différentes « gagne » des tirages chanceux. Pour comparer objectivement, on mesure la qualité
**réelle** de la solution renvoyée : F̂(s) = moyenne de R réévaluations indépendantes, qui ne comptent pas dans le budget.

Le cache (results/reevaluations.jsonl) garde toutes les réévaluations faites : un même placement n'est jamais
réévalué deux fois pour rien, quel que soit le notebook qui le demande.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from goc.paths import RESULTS_ROOT

from .instance import load_instance
from .problem import Problem

CACHE_PATH = RESULTS_ROOT / "reevaluations.jsonl"


def mapping_key(instance_id, mapping):
    """Clé texte d'un placement d'une instance, par ex. « 3:0 5 2 ... »."""
    return f"{int(instance_id)}:" + " ".join(str(int(u)) for u in mapping)


class ReevaluationCache:
    """Réévaluations déjà faites : clé (instance, placement) -> liste des coûts observés."""

    def __init__(self, path=CACHE_PATH):
        self.path = Path(path)
        self.samples = {}
        if self.path.exists():
            with self.path.open(encoding="utf-8") as handle:
                for line in handle:
                    if line.strip():
                        row = json.loads(line)
                        self.samples.setdefault(mapping_key(row["instance_id"], row["mapping"]), []).extend(row["costs"])

    def get(self, instance_id, mapping):
        """Coûts déjà observés pour ce placement (liste vide s'il n'a jamais été réévalué)."""
        return self.samples.get(mapping_key(instance_id, mapping), [])

    def add(self, instance_id, mapping, costs):
        """Ajoute des réévaluations au cache (en mémoire et dans le fichier)."""
        if not costs:
            return
        self.samples.setdefault(mapping_key(instance_id, mapping), []).extend(costs)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"instance_id": int(instance_id), "mapping": [int(u) for u in mapping], "costs": [int(c) for c in costs]}) + "\n")


def _evaluate_task(task):
    """Réévalue un placement `runs` fois (fonction séparée pour les processus parallèles)."""
    instance_id, mapping, runs = task
    return instance_id, mapping, Problem(load_instance(instance_id)).fitness_samples(mapping, runs)


def reevaluate(pairs, runs, workers=1, cache=None):
    """Garantit au moins `runs` réévaluations pour chaque couple (instance, placement) ; renvoie {clé: coûts}.

    Seules les réévaluations manquantes sont calculées (en parallèle si workers > 1), puis ajoutées au cache.
    """
    pairs = list(pairs)
    cache = cache or ReevaluationCache()
    unique = {mapping_key(i, m): (int(i), [int(u) for u in m]) for i, m in pairs}
    tasks = [(i, m, runs - len(cache.get(i, m))) for i, m in unique.values() if len(cache.get(i, m)) < runs]
    if tasks:
        if workers > 1:
            with ProcessPoolExecutor(max_workers=workers) as pool:
                outputs = list(pool.map(_evaluate_task, tasks, chunksize=1))
        else:
            outputs = [_evaluate_task(task) for task in tasks]
        for instance_id, mapping, costs in outputs:
            cache.add(instance_id, mapping, costs)
    return {key: cache.get(i, m) for key, (i, m) in unique.items()}


def true_quality(results, runs=10, workers=1, cache=None):
    """Tableau d'une ligne par exécution : coût observé pendant la recherche (b_B) et qualité réelle de la solution
    renvoyée, F̂ = moyenne des `runs` premières réévaluations (et leur écart-type)."""
    cache = cache or ReevaluationCache()
    samples = reevaluate([(r.instance_id, r.best_mapping) for r in results], runs, workers, cache)
    rows = []
    for r in results:
        costs = samples[mapping_key(r.instance_id, r.best_mapping)][:runs]
        rows.append({"algorithm": r.algorithm, "instance_id": r.instance_id, "seed": r.seed, "observed": r.best_cost,
                     "true_mean": float(np.mean(costs)), "true_std": float(np.std(costs)), "mapping": list(r.best_mapping)})
    return pd.DataFrame(rows)
