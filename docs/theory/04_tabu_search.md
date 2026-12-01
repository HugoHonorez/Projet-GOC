# 4. Recherche tabou (*Tabu Search*)

Glover (1986).
Code : `optimizer/algorithms/tabu_search.py` (code de l'équipe, plus l'option de sous-voisinage). Notebook : `08_tabu_search`.
Notations du problème : voir [00_problem_and_graphs.md](00_problem_and_graphs.md).

---

## 4.1 Cas général (cours)

### Principe

La recherche tabou est une recherche locale qui **accepte des solutions moins bonnes** que la solution courante. C'est ce qui lui permet de sortir d'un optimum local. Le risque est de retomber, à l'étape suivante, dans l'optimum qu'on vient de quitter. L'heuristique a donc une **mémoire** : il est interdit (tabou) de revenir sur les dernières solutions explorées ou de refaire les derniers mouvements.

### Algorithme (cours)

```
initialisation : s ← s0,  s* ← s0,  c* ← f(s0),  T ← ∅
répéter
    générer un sous-ensemble V' ⊆ N(s)                      (« perturbation de s suivant N mouvements non tabous »)
    s' ← meilleur élément de V' non tabou, ou tabou mais satisfaisant le critère d'aspiration
    si f(s') < c* :  s* ← s',  c* ← f(s')
    mettre à jour T ;  s ← s'
jusqu'à la condition d'arrêt
```

Formellement, à l'itération $t$, l'ensemble des voisins **admissibles** et le choix sont :

$$
A_t = \big\lbrace x \in V'_t \;:\; x \notin T_t \big\rbrace \;\cup\; \big\lbrace x \in V'_t \;:\; f(x) < c^\star_t \big\rbrace, \qquad
s_{t+1} = \arg\min_{x \in A_t} f(x)
$$

**Différence avec la descente** (0.8) : on se déplace **toujours**, vers le meilleur admissible, même si $f(s_{t+1}) > f(s_t)$.

**Exemples du cours.** La liste tabou contient déjà $T = [s_1, s_2, s_3, s_4, s_5]$, et la solution courante est $s_5$, avec $f = 20$.
- Exemple 1 : $N(s_5) = \lbrace s_4[17], s_6[18], s_7[25], s_8[10] \rbrace$. $s_4$ est tabou ; on choisit $s_8[10]$, c'est de l'**intensification**.
- Exemple 2 : $N(s_5) = \lbrace s_4[17], s_6[28], s_7[25], s_8[30] \rbrace$. On choisit $s_7[25]$, **moins bon que la solution courante** : c'est de la **diversification**.

### Pourquoi une mémoire : les cycles

Sans liste tabou, si $s_t$ est un minimum local de $V'_t$, alors $s_{t+1}$ est moins bon. Comme le voisinage est symétrique ($s_t \in N(s_{t+1})$), la règle « meilleur voisin » ramène en général en $s_t$ :

$$
s_{t+2} = s_t \quad \text{(cycle de longueur 2)}
$$

**Propriété.** Si $T_t$ contient les $k$ dernières solutions visitées (liste FIFO du cours), alors $s_{t+1} \notin \lbrace s_{t-k+1}, \dots, s_t \rbrace$. Tout cycle a donc une longueur strictement supérieure à $k$.

### Liste de solutions ou liste de mouvements

- **Solutions complètes** : la liste est exacte, mais coûteuse en mémoire.
- **Mouvements**, ou attributs de mouvements (cours : « ne garder en mémoire que les mouvements précédents ») : la liste est légère, mais **plus restrictive**. Un voisin est tabou dès qu'il refait un mouvement interdit, même s'il n'a jamais été visité.

**Trop ou trop peu** (exemples du cours, $A = \lbrace a, b, c, d, e \rbrace$, solutions = paires) :
- Avec la liste de mouvements « $c \Leftarrow b$, $d \Leftarrow a$, $e \Leftarrow c$ », la paire $\lbrace a, e \rbrace$ devient **inatteignable**, alors qu'elle n'a pas été visitée : la liste est trop restrictive.
- Avec des triplets, la suite $\lbrace a,b,c \rbrace \to \lbrace a,b,d \rbrace \to \lbrace a,c,d \rbrace \to \lbrace a,b,c \rbrace$ **revient** à une solution visitée : la liste ne protège pas de tous les cycles.

### Critère d'aspiration

Cours : « une solution (tabou ou non) satisfait le critère d'aspiration si elle est meilleure que toutes les solutions déjà rencontrées », c'est-à-dire $f(x) < c^\star$.

**Il ne crée pas de cycle.** Chaque fois qu'il joue, $c^\star$ diminue strictement, et cela ne peut arriver qu'un nombre fini de fois.

### Paramètres (cours) et leur effet

| Paramètre | Cours | Petit | Grand |
|---|---|---|---|
| longueur $k$ de $T$ | $k = 7$, « ni trop courte, ni trop longue » | intensification ; risque de cycles | diversification ; risque de bloquer des solutions |
| taille de $V'$ | $V' = N(s)$, ou $N$ mouvements | choix plus aléatoire, itération peu coûteuse | choix déterministe (meilleur voisin), itération coûteuse |
| arrêt | $It = 1000$ itérations, ou $It$ sans amélioration de $s^\star$, ou un temps limite | | |

**Coût.** Une itération évalue $\lvert V' \rvert$ voisins. Avec un budget de $B$ évaluations, on fait donc :

$$
I \approx \frac{B}{\lvert V' \rvert} \text{ itérations}
$$

---

## 4.2 Application au placement de qubits

### a) Voisinage

Le voisinage est celui de 0.8 : échanges de deux qubits logiques, et déplacements d'un qubit logique vers un qubit physique libre.

$$
\lvert N(s) \rvert = \frac{n(n-1)}{2} + n(m-n)
$$

| Instance | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| $\lvert N(s) \rvert$ | 114 | 120 | 105 | 190 | 162 | 175 | 330 | 330 | 350 |

### b) Attributs tabous (code de l'équipe)

Un attribut $(i, u)$ signifie « le qubit logique $i$ est sur le qubit physique $u$ ».
- **Attributs quittés.** Un échange $(i\ j)$ quitte $\lbrace (i, s(i)), (j, s(j)) \rbrace$ ; un déplacement $i \to v$ quitte $\lbrace (i, s(i)) \rbrace$.
- **Voisin tabou.** Un voisin est tabou s'il **réinstalle** un attribut de $T_t$ :
  - pour l'échange $(i\ j)$ : $(i, s(j))$ ou $(j, s(i))$ ;
  - pour le déplacement $i \to v$ : $(i, v)$.
- **Durée.** Un attribut quitté à l'itération $t$ reçoit l'échéance $t + k$, et il est tabou tant que l'échéance est $> t'$. Il est donc interdit aux itérations $t+1, \dots, t+k-1$ : la **durée effective est $k - 1$**. En particulier, $k = 1$ revient à une recherche **sans** tabou.

C'est la « liste composée de mouvements » du cours, gérée par échéances plutôt que par une file FIFO.

### c) Combien de voisins sont tabous ?

**Proposition.** Notons $\mathcal{A}_t$ les attributs actifs non installés ($s(i) \ne u$).
- Un attribut $(i, u)$ de $\mathcal{A}_t$ est réinstallé par **un seul** voisin : le déplacement $i \to u$ si $u$ est libre, ou l'échange $(i\ j)$ si $u = s(j)$.
- En notant $D_t$ le nombre d'échanges qui réinstallent deux attributs à la fois :

$$
\big\lvert \lbrace x \in N(s_t) : x \text{ tabou} \rbrace \big\rvert = \lvert \mathcal{A}_t \rvert - D_t \;\le\; \lvert \mathcal{A}_t \rvert \;\le\; 2(k-1)
$$

L'égalité a été vérifiée numériquement à chaque itération (instances 3 et 9).

**Interprétation :**
- **La restriction est faible.** Avec $k = 10$, au plus 18 voisins sont interdits sur 105 (instance 3) à 350 (instance 9). La liste tabou interdit essentiellement de **défaire** les $k - 1$ derniers mouvements.
- **Le blocage du cours est négligeable ici.** Dans l'exemple $\lbrace a, e \rbrace$, la liste interdisait une grande partie de l'espace. Ici, il faudrait $k$ de l'ordre de $\lvert N(s) \rvert / 2$ pour qu'elle devienne aussi restrictive.

### d) Coût du code d'origine : $V' = N(s)$

Chaque itération évalue tout le voisinage. Un placement n'est jamais évalué deux fois, mais $N(s_t)$ et $N(s_{t+1})$ ont très peu de voisins communs. On a donc :

$$
I \approx \frac{B - 1}{\lvert N(s) \rvert} \;<\; 2 \quad \text{pour } B = 200 \text{ sur toutes les instances}
$$

**Interprétation :** au budget du projet, le code d'origine évalue le voisinage d'un placement aléatoire et fait au plus un ou deux mouvements. La mémoire tabou ne sert jamais. Ce n'est pas une erreur de l'algorithme, mais il est conçu pour un budget de l'ordre de $It \times \lvert N(s) \rvert$ évaluations.

### e) Sous-voisinage $V'_k$ (option ajoutée)

C'est le « sous-ensemble de solutions voisines » du cours, de taille $k_c$ (paramètre `candidates`) :

$$
V'_{k_c}(s) = \underbrace{\mathrm{best}^{C}_{k_c}\big\lbrace x \in N(s) : x \notin T,\ x \text{ jamais évalué} \big\rbrace}_{\text{au plus } k_c \text{ évaluations}} \;\cup\; \underbrace{\big\lbrace x \in N(s) : x \text{ déjà évalué} \big\rbrace}_{\text{gratuits}}
$$

- **Choix des $k_c$ voisins.**
  - Les $k_c$ meilleurs selon $C$ : c'est gratuit : on n'évalue sur $f$ que les voisins que $C$ juge prometteurs. C'est efficace si $\rho_S(C, F)$ est élevé (instances 2 et 6 à 9).
  - Ou $k_c$ voisins tirés au hasard : c'est sans biais, mais aveugle.
- **Voisins déjà évalués.** Ils sont relus dans la mémoire sans coût. Un voisin tabou déjà connu peut donc encore satisfaire l'aspiration.
- **Budget.** $I \approx B / k_c$, soit 20 itérations pour $k_c = 10$ : la mémoire tabou commence à jouer.

**Égalités.** Les profondeurs sont entières, donc plusieurs voisins admissibles ont souvent la même valeur $f$. Le code retient le premier d'entre eux dans l'ordre de parcours :
- code d'origine : l'ordre de génération (échanges d'indices petits d'abord) ;
- option $C$ : l'ordre de $C$ croissant, donc le voisin de plus petit $C$ à valeur égale.

### f) Bruit : le meilleur voisin est souvent un tirage chanceux

On choisit $s_{t+1} = \arg\min_{x \in V'} f(x)$ avec $f = F + \varepsilon$. Si les $F(x)$ sont proches (à moins de $\varsigma$, voir 0.6), le choix est dominé par $\varepsilon$, et la valeur retenue est biaisée vers le bas :

$$
\mathbb{E}\Big[\min_{x \in V'} \varepsilon_x\Big] = \varsigma\, e_K, \qquad K = \lvert V' \rvert
$$

$e_K$ est l'espérance du minimum de $K$ variables normales centrées réduites (approximation gaussienne) :

| $K$ | 5 | 10 | 20 | 40 | 105 | 350 |
|---|---|---|---|---|---|---|
| $e_K$ | −1,16 | −1,54 | −1,87 | −2,16 | −2,53 | −2,93 |

**Interprétation :**
- **Le biais augmente avec la taille de $V'$.** Avec $V' = N(s)$ (instance 9, $\varsigma \approx 1{,}3$), la valeur retenue est en moyenne 3,8 sous sa vraie valeur.
- **L'erreur persiste.** Avec la mémoire, ce tirage chanceux n'est jamais réévalué : il reste la référence de $c^\star$, et donc du critère d'aspiration.
- **Un petit $V'$ réduit le biais** ($e_{10} = -1{,}54$), en plus de multiplier les itérations.

### g) Étapes à effectuer

```
s ← placement aléatoire (ou initial_mapping : relais depuis GRASP, par exemple)
évaluer s ;  s* ← s ;  T ← ∅
pour t = 0 … It−1, tant que le budget le permet :
    V' ← N(s) (code d'origine)  ou  V'_kc(s) (option : kc voisins non tabous choisis par C ou au hasard, plus les voisins connus)
    évaluer les voisins de V' pas encore en mémoire
    s' ← le meilleur voisin de V' non tabou, ou tabou mais avec f < f(s*)
    T ← T ∪ {attributs quittés par le mouvement, échéance t + k}
    s ← s' ;  si f(s') < f(s*) : s* ← s'
renvoyer s*
```

### h) Paramètres à étudier (notebook 08)

| Paramètre | Code | Valeurs | Effet attendu |
|---|---|---|---|
| taille de $V'$ | `candidates` | $N(s)$ (origine), 5, 10, 20, 40 | petit : beaucoup d'itérations, choix moins sûr ; grand : peu d'itérations |
| choix de $V'$ | `candidate_selection` | selon $C$, au hasard | $C$ aide là où $\rho_S$ est élevé |
| durée $k$ | `tabu_tenure` | 1 (sans tabou), 3, 5, 10, 20 | petit : cycles ; grand : diversification forcée |
| départ | relais `Hybrid` | aléatoire, GRASP (25 % du budget) | un bon départ donne plus d'itérations utiles |

---

## 4.3 Récapitulatif : général et appliqué

| Élément | Cas général (cours) | Placement de qubits |
|---|---|---|
| Solution | $s \in X$ | placement $s$ (permutation $\sigma$) |
| Voisinage | $N(s)$, ou un sous-ensemble $V'$ | échanges et déplacements ; $V' = N(s)$ (origine) ou $V'_{k_c}$ (option) |
| Liste tabou | $k$ dernières solutions ou derniers mouvements (FIFO) | attributs $(i, u)$ quittés, interdits pendant $k - 1$ itérations |
| Voisins interdits | dépend du codage | au plus $2(k-1)$ sur 105 à 350 |
| Aspiration | meilleure que toutes les solutions rencontrées | $f(x) < f(s^\star)$, aussi pour les voisins déjà en mémoire |
| Coût d'une itération | $\lvert V' \rvert$ évaluations | $\lvert N(s) \rvert$ (origine), ou au plus $k_c$ |
| Arrêt | $It$ itérations, ou un temps limite | budget $B$, ou $It = 500$ |
| Difficulté propre | réglage de $k$ | budget ($I < 2$ à l'origine) et bruit (choix du meilleur voisin biaisé) |
