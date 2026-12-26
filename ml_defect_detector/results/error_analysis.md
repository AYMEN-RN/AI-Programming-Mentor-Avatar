# Analyse qualitative des erreurs — CodeBERT

Jeu de test : `data/processed/test.csv` (840 exemples).

## 1. Métriques globales sur le test

| Modèle | Accuracy | Precision macro | Recall macro | F1 macro | F1 weighted |
|---|---:|---:|---:|---:|---:|
| Baseline | 0.5440 | 0.5411 | 0.5440 | 0.5327 | 0.5327 |
| CodeBERT | 0.6714 | 0.7014 | 0.6714 | 0.6780 | 0.6780 |

## 2. Évaluation binaire clean vs defective

| Modèle | Accuracy | Precision | Recall | F1 | Clean recall | Defective recall |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 0.7988 | 0.8498 | 0.9214 | 0.8842 | 0.1857 | 0.9214 |
| Codebert | 0.8048 | 0.8743 | 0.8943 | 0.8842 | 0.3571 | 0.8943 |

Matrice binaire CodeBERT : TN=50, FP=90, FN=74, TP=626.

## 3. Paires de confusion les plus fréquentes (CodeBERT)

| Vrai label | Label prédit | Nombre | Part des erreurs |
|---|---|---:|---:|
| clean | name_error | 45 | 16.3% |
| clean | logic_bug | 32 | 11.6% |
| logic_bug | clean | 26 | 9.4% |
| name_error | clean | 19 | 6.9% |
| type_error | name_error | 19 | 6.9% |
| index_key_error | logic_bug | 16 | 5.8% |
| syntax_error | name_error | 15 | 5.4% |
| index_key_error | clean | 13 | 4.7% |
| logic_bug | name_error | 11 | 4.0% |
| type_error | logic_bug | 11 | 4.0% |
| index_key_error | name_error | 10 | 3.6% |
| clean | index_key_error | 9 | 3.3% |
| name_error | logic_bug | 9 | 3.3% |
| syntax_error | clean | 8 | 2.9% |
| type_error | clean | 8 | 2.9% |
| logic_bug | index_key_error | 5 | 1.8% |
| name_error | index_key_error | 4 | 1.4% |
| type_error | index_key_error | 4 | 1.4% |
| name_error | type_error | 3 | 1.1% |
| clean | syntax_error | 2 | 0.7% |

## 4. Analyse des erreurs sur la classe `clean`

- Exemples `clean` dans le test : **140**
- Correctement prédits `clean` : **50** (35.71%)
- Mal classés comme défectueux : **90** (64.29%)

Répartition des fausses prédictions sur les exemples `clean` :

| Label prédit | Nombre |
|---|---:|
| name_error | 45 |
| logic_bug | 32 |
| index_key_error | 9 |
| type_error | 2 |
| syntax_error | 2 |

La confusion dominante pour `clean` est `clean -> name_error`. Le rappel binaire `clean` de CodeBERT est de 0.3571, ce qui indique que le modèle confond surtout certains codes sains avec des bugs plutôt que de manquer des bugs flagrants.

## 5. Douze exemples concrets mal classés (CodeBERT)

Les exemples sont regroupés par vrai label (`clean`, `logic_bug`, `name_error`), en priorisant les erreurs à plus forte confiance.

### Exemple 1

- **id** : `test_277`
- **func_id** : `func_11ee3fc4b3a0`
- **vrai_label** : `clean`
- **subtype** : `clean`
- **label_prédit** : `index_key_error`
- **score de confiance** : 0.9709 (97.1%)
- **extrait de code** :

```python
def sort_tuple(tup): 
	lst = len(tup) 
	for i in range(0, lst): 
		for j in range(0, lst-i-1): 
			if (tup[j][-1] > tup[j + 1][-1]): 
				temp = tup[j] 
				tup[j]= tup[j + 1] 
				tup[j + 1]= temp 
	return tup
```

### Exemple 2

- **id** : `test_94`
- **func_id** : `func_271215a2ec0d`
- **vrai_label** : `clean`
- **subtype** : `clean`
- **label_prédit** : `type_error`
- **score de confiance** : 0.9618 (96.2%)
- **extrait de code** :

```python
def add_elements(arr, k):
    """
    Given a non-empty array of integers arr and an integer k, return
    the sum of the elements with at most two digits from the first k elements of arr.

    Example:

        Input: arr = [111,21,3,4000,5,6,7,8,9], k = 4
        Output: 24 # sum of 21 + 3
# ... (tronqué)
```

### Exemple 3

- **id** : `test_146`
- **func_id** : `func_7a3b9ebc1aa0`
- **vrai_label** : `clean`
- **subtype** : `clean`
- **label_prédit** : `index_key_error`
- **score de confiance** : 0.8814 (88.1%)
- **extrait de code** :

```python
def get_maxgold(gold, m, n): 
    goldTable = [[0 for i in range(n)] 
                        for j in range(m)]   
    for col in range(n-1, -1, -1): 
        for row in range(m):  
            if (col == n-1): 
                right = 0
            else: 
                right = goldTable[row][col+1] 
# ... (tronqué)
```

### Exemple 4

- **id** : `test_483`
- **func_id** : `func_97007cad76b1`
- **vrai_label** : `clean`
- **subtype** : `clean`
- **label_prédit** : `index_key_error`
- **score de confiance** : 0.8628 (86.3%)
- **extrait de code** :

```python
M = 100
def maxAverageOfPath(cost, N): 
	dp = [[0 for i in range(N + 1)] for j in range(N + 1)] 
	dp[0][0] = cost[0][0] 
	for i in range(1, N): 
		dp[i][0] = dp[i - 1][0] + cost[i][0] 
	for j in range(1, N): 
		dp[0][j] = dp[0][j - 1] + cost[0][j] 
	for i in range(1, N): 
# ... (tronqué)
```

### Exemple 5

- **id** : `test_779`
- **func_id** : `func_11ee3fc4b3a0`
- **vrai_label** : `logic_bug`
- **subtype** : `wrong_comparison_op`
- **label_prédit** : `index_key_error`
- **score de confiance** : 0.9709 (97.1%)
- **extrait de code** :

```python
def sort_tuple(tup): 
	lst = len(tup) 
	for i in range(0, lst): 
		for j in range(0, lst-i-1): 
			if (tup[j][-1] >= tup[j + 1][-1]): 
				temp = tup[j] 
				tup[j]= tup[j + 1] 
				tup[j + 1]= temp 
	return tup
```

### Exemple 6

- **id** : `test_87`
- **func_id** : `func_8bfd3c22ea69`
- **vrai_label** : `logic_bug`
- **subtype** : `overwrite_instead_of_accumulate`
- **label_prédit** : `index_key_error`
- **score de confiance** : 0.9665 (96.7%)
- **extrait de code** :

```python
def is_sublist(l, s):
	sub_set = False
	if s == []:
		sub_set = True
	elif s == l:
		sub_set = True
	elif len(s) > len(l):
		sub_set = False
	else:
# ... (tronqué)
```

### Exemple 7

- **id** : `test_491`
- **func_id** : `func_271215a2ec0d`
- **vrai_label** : `logic_bug`
- **subtype** : `wrong_comparison_op`
- **label_prédit** : `type_error`
- **score de confiance** : 0.9605 (96.1%)
- **extrait de code** :

```python
def add_elements(arr, k):
    """
    Given a non-empty array of integers arr and an integer k, return
    the sum of the elements with at most two digits from the first k elements of arr.

    Example:

        Input: arr = [111,21,3,4000,5,6,7,8,9], k = 4
        Output: 24 # sum of 21 + 3
# ... (tronqué)
```

### Exemple 8

- **id** : `test_207`
- **func_id** : `func_f25928aa9b00`
- **vrai_label** : `logic_bug`
- **subtype** : `wrong_comparison_op`
- **label_prédit** : `index_key_error`
- **score de confiance** : 0.8500 (85.0%)
- **extrait de code** :

```python
def update_policy(self):
        """
        Updates the policy.
        """
        self.demonstration_buffer.update_buffer.shuffle()
        batch_losses = []
        num_batches = min(len(self.demonstration_buffer.update_buffer['actions']) //
                          self.n_sequences, self.batches_per_epoch)
        for i in range(num_batches):
# ... (tronqué)
```

### Exemple 9

- **id** : `test_470`
- **func_id** : `func_6504d439bd25`
- **vrai_label** : `name_error`
- **subtype** : `variable_typo`
- **label_prédit** : `logic_bug`
- **score de confiance** : 0.8217 (82.2%)
- **extrait de code** :

```python
def maybe_infer_freq(freq):
    """
    Comparing a DateOffset to the string "infer" raises, so we need to
    be careful about comparisons.  Make a dummy variable `freq_infer` to
    signify the case where the given freqx is "infer" and set freq to None
    to avoid comparison trouble later on.

    Parameters
    ----------
# ... (tronqué)
```

### Exemple 10

- **id** : `test_158`
- **func_id** : `func_05345da1ab1f`
- **vrai_label** : `name_error`
- **subtype** : `uninitialized_var`
- **label_prédit** : `index_key_error`
- **score de confiance** : 0.7890 (78.9%)
- **extrait de code** :

```python
from collections import Counter 
	
def second_frequent(input): 
	dict = Counter(input) 
	second_large = value[1] 
	for (key, val) in dict.items(): 
		if val == second_large: 
			return (key)
```

### Exemple 11

- **id** : `test_644`
- **func_id** : `func_e3bb88144ada`
- **vrai_label** : `name_error`
- **subtype** : `variable_typo`
- **label_prédit** : `logic_bug`
- **score de confiance** : 0.7675 (76.7%)
- **extrait de code** :

```python
def state_dict(self) -> Dict[str, Any]:
        """
        Returns the state of the scheduler as a ``dict``.
        """
        return {key: valu for key, value in self.__dict__.items() if key != 'optimizer'}
```

### Exemple 12

- **id** : `test_117`
- **func_id** : `func_519c203ff6ca`
- **vrai_label** : `name_error`
- **subtype** : `variable_typo`
- **label_prédit** : `index_key_error`
- **score de confiance** : 0.6522 (65.2%)
- **extrait de code** :

```python
def sari_score(predictions, labels, features, **unused_kwargs):
  """Computes the SARI scores from the given source, prediction and targets.

  An approximate SARI scoring method since we do not glue word pieces or
  decode the ids and tokenize the output. By default, we use ngram order of 4.
  Also, this does not have beam search.

  Args:
    predictions: tensor, model predictions.
# ... (tronqué)
```

## 6. Observations globales

- CodeBERT améliore nettement l'Accuracy et le F1 macro par rapport au baseline TF-IDF + LogReg.
- La classe `clean` reste la plus difficile : le modèle produit relativement peu de faux positifs sur les erreurs (bonne précision globale) mais a un rappel `clean` limité.
- Les erreurs restantes sont majoritairement des confusions entre sous-types de bugs proches (`name_error`/`logic_bug`, `index_key_error`/`type_error`), ce qui est cohérent avec des mutations syntaxiquement valides et sémantiquement subtiles.
