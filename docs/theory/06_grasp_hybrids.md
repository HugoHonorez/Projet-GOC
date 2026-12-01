# 6. Hybrides GRASP > recherche tabou et GRASP > recuit simulé

Briques : GRASP ([02_grasp.md](02_grasp.md)), recherche tabou ([04_tabu_search.md](04_tabu_search.md)), recuit simulé ([05_simulated_annealing.md](05_simulated_annealing.md)).
Code : `optimizer/algorithms/hybrid.py` et `optimizer/hybrid/` (framework), `StudentCode_GRASP_tabu.py` et `StudentCode_GRASP_annealing.py` (fichiers autonomes à rendre).
Notebooks : `09_grasp_tabu`, `10_grasp_annealing`, `11_grasp_tabu_vs_annealing`.
Notations du problème : voir [00_problem_and_graphs.md](00_problem_and_graphs.md).

---

## 6.1 Cas général (cours)

### Pourquoi hybrider

Une métaheuristique a ses forces et ses faiblesses. L'hybridation associe deux méthodes **complémentaires** pour que chacune compense la faiblesse de l'autre :
- une méthode **constructive** (GRASP) place vite la recherche dans une bonne région, mais n'améliore pas finement une solution ;
- une **recherche locale** (tabou, recuit) améliore finement une solution, mais partant d'un point quelconque, elle met longtemps à trouver une bonne région.

### Classification (cours)

| Niveau | Définition | Exemple ici |
|---|---|---|
| **bas niveau** | une méthode est un composant de l'autre | une recherche tabou courte après chaque itération de GRASP |
| **haut niveau, mode relais** | la sortie d'une méthode est l'entrée de la suivante | GRASP, puis recherche tabou (ou recuit) depuis la meilleure solution de GRASP |

### Relais : partage du budget

Avec un budget de $B$ évaluations de $f$, la première méthode reçoit la part $\psi$, la seconde le reste, et repart de la meilleure solution $s^\star$ de la première :

$$
B_1 = \psi B, \qquad B_2 = (1 - \psi) B, \qquad x_0^{(2)} = s^\star_1
$$

### L'arbitrage du multi-départ

GRASP est un multi-départ : si un départ mène à une bonne solution avec la probabilité $q$, au moins un départ réussit parmi $K$ avec la probabilité

$$
\mathbb{P}(\text{au moins un succes}) = 1 - (1 - q)^K
$$

- **Au bas niveau**, la recherche locale sur $f$ améliore chaque départ ($q$ augmente), mais chaque itération coûte plus cher, donc $K$ diminue.
- **En relais**, GRASP garde un grand $K$, puis l'effort sur $f$ se concentre une seule fois, sur la meilleure solution.

---

## 6.2 Application au placement de qubits

### a) Le principe en une phrase

$C$ (gratuit) choisit la région, $f$ (coûteuse et bruitée) affine. GRASP n'utilise que $C$ pour construire et améliorer ; la recherche tabou ou le recuit n'utilisent que $f$ pour décider.

### b) GRASP > recherche tabou

- **Partage** : $\psi = 0{,}25$. Avec $B = 500$ : 125 évaluations pour GRASP (125 placements construits, améliorés sur $C$ puis évalués), 375 pour la recherche tabou.
- **Recherche tabou** : à chaque itération, sous-voisinage $V'_{20}$ = les 20 voisins non tabous, jamais évalués, de plus petit $C$, plus les voisins déjà évalués (gratuits) ; déplacement vers le meilleur voisin admissible, même s'il est moins bon ; attributs $(i, u)$ quittés interdits pendant 9 itérations (durée $k = 10$) ; aspiration si $f(x) < c^\star$.
- **Nombre d'itérations** :

$$
I_{\mathrm{tabou}} \approx \frac{(1 - \psi)\,B}{k_c} = \frac{375}{20} \approx 18
$$

Sans le sous-voisinage, une itération coûterait tout le voisinage, $\lvert N(s) \rvert$ = 105 à 350 évaluations : 1 à 3 itérations seulement.

### c) GRASP > recuit simulé

- **Partage** : $\psi = 0{,}5$. Avec $B = 500$ : 250 évaluations pour GRASP, 250 pour le recuit.
- **Voisin** : un qubit logique tiré au hasard va sur un qubit physique **adjacent** à sa position ; si celui-ci est occupé, les deux qubits échangent leurs places. Ce sont de petits pas, qui gardent la structure trouvée par GRASP.
- **Acceptation** (Metropolis) :

$$
P(\text{accepter}) = \min\big(1,\ e^{-\Delta f / T}\big)
$$

- **Refroidissement calé sur le budget** : paliers de $L = 30$ voisins, $T \leftarrow \lambda T$, avec $\lambda$ choisi pour aller de $T_0 = 0{,}5$ à $T_f = 0{,}05$ exactement sur les $R$ évaluations restantes :

$$
\lambda = \left(\frac{T_f}{T_0}\right)^{L / (R - 1)}, \qquad R = 250 \;\Rightarrow\; \lambda \approx 0{,}76, \ \text{8 paliers}
$$

- **Pourquoi $T_0 = 0{,}5$** : une détérioration d'une unité est acceptée avec la probabilité $e^{-2} \approx 14\,\%$ au départ, presque jamais à la fin. Trop froid ($T_0 = 0{,}1$), le recuit se bloque à l'optimum local de $f$ le plus proche ; trop chaud ($T_0 = 2$), il s'éloigne de la région de GRASP et devient irrégulier (notebook 10).

### d) Tabou ou recuit : deux façons de sortir d'un optimum local

| | recherche tabou | recuit simulé |
|---|---|---|
| un pas | le meilleur de 20 voisins choisis par $C$ | un seul voisin tiré au hasard |
| quand rien n'améliore | avance quand même vers le meilleur voisin autorisé | accepte parfois de remonter, de moins en moins souvent |
| mémoire | coûts déjà mesurés + interdictions | aucune |

### e) Relais ou bas niveau

Au bas niveau (tabou courte de $I$ mouvements ou recuit court de $M$ pas après chaque itération de GRASP), le nombre de constructions devient

$$
K_{\mathrm{tabou}} \approx \frac{B}{1 + I\,k_c}, \qquad K_{\mathrm{recuit}} \approx \frac{B}{1 + M}
$$

soit 6 à 18 constructions au lieu de 200 avec $B = 200$. GRASP ne trouve plus la bonne région : ces réglages sont moins bons que GRASP seul sur les instances 7 et 9 (notebooks 09 et 10). **À ce budget, il vaut mieux beaucoup construire, puis intensifier une seule fois.**

### f) Procédure des fichiers `StudentCode_GRASP_tabu.py` et `StudentCode_GRASP_annealing.py`

1. **Exécutions** de $B = 500$ évaluations (GRASP puis tabou ou recuit), répétées tant qu'il reste du temps : jusqu'à 85 % de `TIME_LIMIT` = 280 s.
2. **Choix final** (`race`) avec des évaluations neuves : chaque placement trouvé est mesuré 10 fois ; les 5 meilleurs en moyenne sont mesurés 20 fois de plus ; on rend celui de plus petite moyenne sur 30 mesures.
3. **Fichier** `<GROUPE>_Challenge_<n>.txt` : le placement, puis la médiane de ses 30 mesures.

**Pourquoi des moyennes.** La fitness est bruitée, $f(s) = F(s) + \varepsilon$ : le meilleur coût vu pendant la recherche est souvent un tirage chanceux (malédiction du vainqueur, 0.6). Si $\varsigma$ est l'écart-type du bruit, la moyenne de $r$ mesures a un écart-type $\sqrt{r}$ fois plus petit :

$$
\bar f_r = \frac{1}{r} \sum_{j=1}^{r} f_j, \qquad \mathrm{std}(\bar f_r) = \frac{\varsigma}{\sqrt{r}}
$$

Avec 10 mesures, le bruit est divisé par environ 3 ; avec 30, par environ 5,5.

**Pourquoi 280 s et pas 300 s.** Marge de sécurité : le chronomètre démarre après le chargement de Qiskit et de l'instance ; une évaluation en cours n'est jamais coupée ; le choix final ne vérifie le temps qu'après chaque tour de mesures ; la machine de correction peut être plus lente.

| Réglage | Tabou | Recuit |
|---|---|---|
| `RUN_BUDGET` | 500 | 500 |
| `GRASP_SHARE` ($\psi$) | 0,25 | 0,5 |
| `ALPHA` (RCL de GRASP) | 0,1 | 0,1 |
| étape 2 | `TENURE` = 10, `CANDIDATES` = 20, `MAX_ITER` = 500 | `T0` = 0,5, `TF` = 0,05, `MOVES` = 30 |
| `TIME_LIMIT`, `FINAL_SHARE` | 280 s, 0,15 | 280 s, 0,15 |

### g) Résultats (notebook 11)

Qualité réelle $\hat F$ (moyenne de 10 réévaluations hors budget), score $S$ = moyenne sur les 9 instances et 5 graines, plus petit = mieux :

| | $S$ avec $B = 200$ | $S$ avec $B = 500$ |
|---|---|---|
| recherche tabou seule | 91,90 | |
| recuit simulé seul | 97,74 | |
| GRASP seul | 80,57 | |
| GRASP > tabou | 79,63 | 78,41 |
| GRASP > recuit | 81,07 | 78,57 |

- **GRASP est indispensable** : seuls, le tabou et le recuit restent loin derrière.
- **Entre tabou et recuit, pas de gagnant net** : aucun écart significatif (test de Wilcoxon apparié, $p = 0{,}67$ avec $B = 200$, $p = 0{,}51$ avec $B = 500$). Le tabou est meilleur là où $C$ guide mal (instance 3 : 129,7 contre 138,6 avec $B = 500$), le recuit sur les instances 4, 5 et 8.
- **L'étape 2 rapporte surtout là où il reste du chemin après GRASP** (instances 3, 5 et 9) ; là où GRASP trouve déjà l'optimum (instances 2, 6, 7), elle n'ajoute rien.

### h) Où est quoi dans les fichiers `StudentCode`

| Code | Rôle |
|---|---|
| `W`, `D`, `degree`, `distance_cost` | matrice d'interaction, distances (Floyd-Warshall), coût de distance $C$ |
| `order`, `construct` | construction GRASP (ordre, coût ajouté $g(u)$, RCL) |
| `local_search_on_c` | descente sur $C$ (formules $\Delta C$ de 2.2 d) |
| `grasp` | boucle GRASP (un placement évalué par itération, doublons sautés) |
| `moves`, `tabu_search` | recherche tabou (fichier tabou) |
| `adjacent`, `annealing` | recuit simulé (fichier recuit) |
| `evaluate`, `Stop`, `run` | une exécution et son budget |
| boucle principale, `race`, `mean` | répétition des exécutions et choix final |

---

## 6.3 Récapitulatif

| | GRASP > tabou | GRASP > recuit |
|---|---|---|
| étape 1 | GRASP, 25 % du budget | GRASP, 50 % du budget |
| étape 2 | tabou, $V'_{20}$ choisi par $C$, $k = 10$ | recuit, voisin adjacent, $T$ : 0,5 → 0,05 |
| sortie d'un optimum local | meilleur voisin admissible, interdictions | acceptation de Metropolis |
| point fort | instances où $C$ guide mal (3) | instances 4, 5, 8 |
| $S$ ($B = 500$) | 78,41 | 78,57 |
