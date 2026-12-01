# 5. Recuit simulé (*Simulated Annealing*)

Kirkpatrick et al. (1983), Černý (1985).
Code : `optimizer/algorithms/simulated_annealing.py` (code de l'équipe, version 2, corrigé et calé sur le budget). Hybride avec GRASP : notebook `10_grasp_annealing`.
Notations du problème : voir [00_problem_and_graphs.md](00_problem_and_graphs.md).

---

## 5.1 Cas général (cours)

### Principe

Le recuit simulé est une recherche locale qui accepte parfois une solution **moins bonne**, pour sortir des minima locaux. L'image vient de la métallurgie : un métal chauffé puis refroidi **lentement** forme une structure sans défaut, c'est-à-dire d'énergie minimale. La solution joue le rôle de l'état du métal, le coût $f$ celui de l'énergie, et $T$ celui de la température.

### Algorithme (cours)

```
initialiser(s) ;  T ← T0 ;  m ← s
faire
    pour i = 1 … p                                (un palier : p itérations à température constante)
        s' ← voisin aléatoire de s
        si f(s') ≤ f(s)  ou  r < P(s, s', T)  (r ~ U(0,1))  alors  s ← s'
        si f(s) < f(m) alors m ← s
    T ← α T                                       (0 < α < 1)
tant que T > Tf
renvoyer m
```

**Probabilité d'acceptation** (distribution de Boltzmann, critère de Metropolis) :

$$
P(s, s', T) = \exp\!\left(-\frac{\Delta f}{T}\right), \qquad \Delta f = f(s') - f(s) > 0
$$

**Les trois propriétés du cours** sont vérifiées :
1. $P \in [0, 1]$.
2. À température fixée, une détérioration plus faible est plus probable : $\Delta f_1 \le \Delta f_2 \Rightarrow P_1 \ge P_2$.
3. À détérioration fixée, $P$ croît avec $T$ : $T_1 < T_2 \Rightarrow P(T_1) \le P(T_2)$.

**Interprétation** (cours) :
- $T$ grand : $P \to 1$, presque tout voisin est accepté. C'est une marche aléatoire, donc de la **diversification**.
- $T$ petit : $P \to 0$, seules les améliorations et les égalités passent. C'est une descente, donc de l'**intensification**.
- Le refroidissement fait passer progressivement de l'une à l'autre.

### Profil de température et nombre d'évaluations

Avec un refroidissement géométrique $T_k = T_0\,\alpha^k$, le nombre de paliers et d'évaluations est :

$$
K = \left\lceil \frac{\ln(T_f / T_0)}{\ln \alpha} \right\rceil, \qquad \text{évaluations} = p\,K
$$

**Exemple du cours** : $T_0 = 100$, $T_f = 0{,}01$, $\alpha = 0{,}9$, $p = 10$. On obtient $K = \lceil \ln 10^{-4} / \ln 0{,}9 \rceil = 88$ paliers, soit 880 itérations.

### Paramètres (cours)

| Paramètre | Rôle | Petit | Grand |
|---|---|---|---|
| $T_0$ | température initiale | départ en descente | départ en marche aléatoire |
| $\alpha$ | vitesse de refroidissement | refroidissement rapide | refroidissement lent |
| $p$ | taille du palier | | plus de voisins à chaque température |
| $T_f$, arrêt | fin de la recherche | | |
| $N(s)$, solution initiale | dépendent du problème | | |

« Si les valeurs des paramètres sont petites, il y a surtout de l'intensification ; si elles sont grandes, plus de diversification » (cours).

---

## 5.2 Application au placement de qubits

### a) Voisinage du recuit de l'équipe (version 2, corrigée)

On tire un qubit logique $i$ uniformément, puis un qubit physique $v$ **voisin sur la puce** de $s(i)$, c'est-à-dire $\lbrace s(i), v \rbrace \in E_C$ :

$$
s'(i) = v, \qquad
s'(j) = s(i) \ \text{si } v = s(j) \ (\text{échange}), \qquad
s'(k) = s(k) \ \text{sinon}
$$

$$
\lvert N_{\mathrm{SA}}(s) \rvert = \sum_{i} \deg_C\big(s(i)\big) \approx n\,\bar d_C \quad (27 \text{ à } 52), \qquad \text{contre } \lvert N(s) \rvert = 105 \text{ à } 350
$$

**Interprétation :**
- **Le voisinage est petit et local.** Un qubit ne bouge que d'un pas sur la puce, et la distance entre ses partenaires et lui change d'au plus 1 : $\lvert d(v, s(k)) - d(s(i), s(k)) \rvert \le 1$. Le recuit fait donc de petits pas, ce qui convient à l'affinage d'une bonne solution, mais traverse lentement l'espace.
- **Deux défauts du code d'origine sont corrigés.** Les voisins étaient pris dans le graphe orienté de la puce : sur la puce de 16 qubits, certains qubits n'ont aucun successeur et étaient bloqués. Le test `base in sol_actuel` comparait un indice de qubit logique aux qubits physiques.

### b) Probabilités d'acceptation : les profondeurs sont entières

$f$ est entière, donc toute détérioration vaut $\Delta f \ge 1$. Probabilité d'accepter une détérioration $\Delta f$ à la température $T$ :

| $T$ \ $\Delta f$ | 1 | 2 | 5 | 10 |
|---|---|---|---|---|
| 20 | 0,95 | 0,90 | 0,78 | 0,61 |
| 5 | 0,82 | 0,67 | 0,37 | 0,14 |
| 2 | 0,61 | 0,37 | 0,08 | 0,007 |
| 0,5 | 0,14 | 0,02 | $5 \cdot 10^{-5}$ | $\approx 0$ |
| 0,1 | $5 \cdot 10^{-5}$ | $\approx 0$ | $\approx 0$ | $\approx 0$ |

**Interprétation :**
- **En dessous de $T \approx 0{,}2$, le recuit est une descente qui accepte les égalités** : $\Delta f = 0$ passe toujours, ce qui permet de traverser les plateaux de $f$.
- **À $T = 20$ (réglage de l'équipe), c'est une marche aléatoire**, car presque tout est accepté.
- **Le bruit s'ajoute.** On compare des valeurs bruitées : $\Delta f = \Delta F + (\varepsilon' - \varepsilon)$, avec $\operatorname{Var} = 2\varsigma^2$ (voir 0.6). Sur l'instance 2 ($\bar\varsigma = 10{,}6$), même $T = 0{,}1$ accepte souvent des solutions vraiment moins bonnes, parce que le bruit leur a donné une petite valeur.

### c) Refroidissement calé sur le budget (modification)

Pour atteindre exactement $T_f$ quand les $R$ évaluations restantes sont consommées (paliers de $p$ voisins) :

$$
K = \frac{R - 1}{p}, \qquad \alpha = \left(\frac{T_f}{T_0}\right)^{1/K}
$$

Avec $R = B = 200$, $p = 30$, $T_0 = 0{,}5$ et $T_f = 0{,}05$ : $K \approx 6{,}6$ et $\alpha \approx 0{,}71$.

Le réglage d'origine ($T_0 = 20$, $\alpha = 0{,}95$) demande $p \lceil \ln(0{,}05/20) / \ln 0{,}95 \rceil = 30 \times 117 = 3\,510$ évaluations. Avec $B = 200$, il s'arrête au 7e palier, à $T \approx 14$ : il n'a jamais refroidi. L'étude de réglage (instances 1, 3, 7, 9) a retenu $T_0 = 0{,}5$, qui revient à une descente avec traversée des plateaux, et le départ identité de l'équipe.

### d) Relais avec GRASP (notebook 10)

GRASP reçoit la part $\psi B$ et fournit $s^\star$, un optimum local de $C$ déjà évalué. Le recuit repart de $s^\star$ avec les $R = (1-\psi)B$ évaluations restantes, et son refroidissement est recalculé sur $R$.

- **$T_0$ doit être petit.** Partir d'une bonne solution avec un $T_0$ élevé la détruirait : la première phase serait une marche aléatoire qui s'en éloigne.
- **Le recuit devient une recherche locale sur $f$** autour de $s^\star$, qui traverse les plateaux. C'est le même rôle que la recherche tabou dans `GRASP > tabu`, mais avec un voisinage plus petit et un choix aléatoire plutôt que le meilleur voisin.

**Bas niveau.** Un recuit court de $M$ voisins (brique `short_annealing`) est appliqué à la solution de chaque itération de GRASP. On fait alors $K_{\mathrm{GRASP}} \approx B/(1 + M)$ itérations, soit 18 pour $M = 10$.

### e) Étapes à effectuer

```
s ← identité (ou s* de GRASP en relais) ;  évaluer s
K ← (R − 1)/p ;  α ← (Tf/T0)^(1/K) ;  T ← T0
tant que T > Tf et que le budget le permet :
    répéter p fois :
        i ← qubit logique uniforme ;  v ← voisin de s(i) sur la puce (non orienté)
        s' ← s avec i sur v (échange si v est occupé) ;  évaluer s'
        accepter si Δf ≤ 0, sinon avec la probabilité exp(−Δf/T)
        mettre à jour la meilleure solution
    T ← α T
```

---

## 5.3 Récapitulatif : général et appliqué

| Élément | Cas général (cours) | Placement de qubits |
|---|---|---|
| Voisin | aléatoire dans $N(s)$ | un qubit vers un qubit physique adjacent, échange si occupé |
| Acceptation | $\exp(-\Delta f / T)$ | idem ; $\Delta f \ge 1$ (profondeurs entières), bruité |
| Profil | $T \leftarrow \alpha T$ tous les $p$ voisins | $\alpha$ calculé pour atteindre $T_f$ en fin de budget |
| Paramètres | $T_0 = 100$, $T_f = 0{,}01$, $p = 10$, $\alpha = 0{,}9$ | $T_0 = 0{,}5$, $T_f = 0{,}05$, $p = 30$, $\alpha \approx 0{,}71$ |
| Départ | aléatoire | identité, ou $s^\star$ de GRASP en relais |
