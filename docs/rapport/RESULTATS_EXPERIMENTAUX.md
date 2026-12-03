# Résultats expérimentaux de la phase 3

## Protocole

FinBERT a exécuté les essais sur le CPU Intel Core i5-11400H avec 15,84 Gio de RAM utilisable et PyTorch `2.15.0+cpu`. Le modèle `ProsusAI/finbert`, révision `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`, comporte 109 484 547 paramètres. Son architecture est `BertForSequenceClassification` à 12 couches. L'ordre des classes issu de `id2label` est positif, négatif, neutre. Les essais utilisent le cache de poids safetensors et `HF_HUB_OFFLINE=1`. [Documentation de FinBERT et licence CC BY-NC-SA 4.0](https://huggingface.co/ProsusAI/finbert)

La confiance est le maximum des trois probabilités après softmax. Le score est `P(positif) − P(négatif)`. L'étiquette dépend de la classe de probabilité maximale, ce qui permet à un titre neutre d'avoir un score différent de zéro.

## Énoncés financiers synthétiques

| Énoncé | P(positif) | P(négatif) | P(neutre) | Prédiction | Confiance | Score |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Microsoft reported stronger than expected quarterly earnings. | 0,943542 | 0,037158 | 0,019299 | Positif | 0,943542 | +0,906384 |
| The company announced a significant decline in revenue and operating profit. | 0,007653 | 0,974591 | 0,017756 | Négatif | 0,974591 | −0,966937 |
| The company will publish its quarterly financial report on Friday. | 0,018046 | 0,062936 | 0,919018 | Neutre | 0,919018 | −0,044890 |

Ces trois exemples vérifient le fonctionnement de la chaîne d'inférence. Une mesure de la performance scientifique nécessite un corpus annoté et un protocole d'évaluation séparé.

## Actualités collectées

La copie de la base phase 2.1 contenait 23 articles et 24 observations de source. Les quatre entreprises sans titre admissible ont une moyenne et une couverture `null`. Tous les titres admissibles de cette base concernent Microsoft.

| Société | Collectés | Admissibles | Classés | Contexte seul | Positifs / négatifs / neutres | Score moyen | Confiance moyenne | Couverture |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| AAPL | 3 | 0 | 0 | 3 | 0 / 0 / 0 | `null` | `null` | `null` |
| NVDA | 7 | 0 | 0 | 7 | 0 / 0 / 0 | `null` | `null` | `null` |
| MSFT | 13 | 5 | 5 | 8 | 0 / 3 / 2 | −0,531804 | 0,926455 | 100 % |
| TSLA | 0 | 0 | 0 | 0 | 0 / 0 / 0 | `null` | `null` | `null` |
| AMZN | 0 | 0 | 0 | 0 | 0 / 0 / 0 | `null` | `null` | `null` |

### Prédictions Microsoft

| Sujet du titre et source | P(positif) | P(négatif) | P(neutre) | Prédiction | Confiance | Score |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Repli du titre Microsoft de 13 % · [The Motley Fool](https://www.fool.com/investing/2026/11/26/tech-stock-sell-off-down-13-is-microsoft-a-buy-now/) | 0,020533 | 0,879434 | 0,100033 | Négatif | 0,879434 | −0,858900 |
| Cours inférieur de 11 % au record · [Foreign Policy Journal](https://www.foreignpolicyjournal.com/2026/11/24/microsoft-nasdaq-msft-stock-price-sits-11-below-record-highs-despite-mondays-nvidia-driven-tech-rally/) | 0,028531 | 0,959217 | 0,012253 | Négatif | 0,959217 | −0,930686 |
| Faut-il acheter Microsoft parmi les grandes valeurs technologiques ? · [The Motley Fool](https://www.fool.com/investing/2026/11/24/is-microsoft-the-best-big-tech-stock-to-buy-now/) | 0,089986 | 0,014506 | 0,895509 | Neutre | 0,895509 | +0,075480 |
| Tableur d'Anthropic et action Microsoft · [The Motley Fool](https://www.fool.com/investing/2026/11/11/anthropic-now-makes-its-own-spreadsheet-software-here-s-what-i-d-do-with-microsoft-stock/) | 0,023562 | 0,028053 | 0,948385 | Neutre | 0,948385 | −0,004491 |
| Abandon d'un projet de centre de données au Texas · [Foreign Policy Journal](https://www.foreignpolicyjournal.com/2026/11/05/microsoft-nasdaq-msft-compounds-nscales-ipo-troubles-by-walking-away-from-texas-data-center-expansion/) | 0,009311 | 0,949732 | 0,040956 | Négatif | 0,949732 | −0,940421 |

Les cinq titres proviennent de GDELT et se répartissent en 60 % de prédictions négatives et 40 % de prédictions neutres. Le score moyen vaut −0,262637 pour les trois titres classés de The Motley Fool et −0,935554 pour les deux titres de Foreign Policy Journal. L'API affiche l'avertissement sous dix documents classés. La couverture de 100 % concerne les cinq titres admissibles de la copie. Les cinq dates de publication sont inconnues dans la base, donc aucune de ces prédictions n'apparaît dans les groupes quotidiens. La date d'indexation GDELT est conservée dans un champ distinct. L'échantillon provient de deux éditeurs et la confiance annoncée ne garantit pas la justesse des étiquettes.

## Vérification HTTP et SQLite

Les trois routes de sentiment ont retourné HTTP 200 via Uvicorn sur l'interface locale. La requête répétée a réutilisé les cinq scores. Le recalcul forcé a mis à jour cinq prédictions. Après les deux opérations, SQLite contenait toujours 23 articles, 24 observations et cinq prédictions pour cinq hachages différents. `PRAGMA integrity_check` a renvoyé `ok` et `PRAGMA foreign_key_check` a renvoyé une liste vide. Les fichiers d'origine de la phase 2.1 ont été lus pour créer la copie SQLite.

Les 41 tests automatisés, dont les 36 tests des phases précédentes, ont réussi en 8,38 s. Les nouveaux tests utilisent des composants simulés pour vérifier notamment les étiquettes, le softmax, le chargement concurrent, le traitement par lots et les états persistés. Les scores ci-dessus proviennent des exécutions locales du modèle réel.

## Mesures de performance sur CPU

| Mesure | Résultat observé |
| --- | ---: |
| Premier chargement depuis le cache local, imports compris | 8,277 s |
| Latence médiane après échauffement, dix appels de un texte | 35,3 ms |
| Débit d'inférence, cinq lots de huit textes courts | 74,79 textes/s |
| Mémoire résidente du processus après l'essai | 767,5 Mio |
| Pic de mémoire résidente du processus | 774,0 Mio |

Un processus Python neuf a exécuté la mesure. Le débit inclut la tokenisation, l'inférence et la construction des résultats Python. La mémoire provient de `GetProcessMemoryInfo` et couvre le processus. Les temps dépendent du matériel, de la charge du poste et de la longueur des textes.

```powershell
.\.venv\Scripts\python.exe -m backend.verify_finbert benchmark
```

## Phase 4 · Exécution réelle du graphe depuis le cache

Deux requêtes HTTP ont exécuté LangGraph `1.2.25` sur `data/phase4-verification/agent.sqlite3`, une copie de la base de la phase 3. Les requêtes utilisaient `cached_only`, 45 jours et un maximum de 25 documents. Les prédictions Microsoft sont celles calculées par FinBERT local lors de la phase 3. Aucun appel aux sources externes et aucune nouvelle inférence n'ont été exécutés pendant ces deux essais.

| Société | Stock dans la fenêtre | Admissibles | Classés | Éditeurs des titres classés | Tours de collecte | Citations | Résultat |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| MSFT | 13 | 5 | 5 | 2 | 0 | 8 | `insufficient_data` avec score moyen de −0,531804 |
| TSLA | 0 | 0 | 0 | 0 | 0 | 0 | `insufficient_data` avec score `null` |

Les deux réponses HTTP 200 ont parcouru `inspect_data → aggregate → assess_evidence → prepare_evidence`. Pour Microsoft, l'inspection a retenu cinq prédictions valides. L'agrégation a retrouvé trois étiquettes négatives, deux neutres et une couverture de 100 % des textes admissibles. L'évaluation a clôturé le chemin en mode cache seul. Les cinq titres datés par leur observation GDELT ont une date de publication inconnue. Les avertissements signalent le seuil de dix titres classés et l'absence de dates de publication. Le paquet contient cinq titres classés et trois citations de contexte. Pour Tesla, l'inspection a constaté l'absence de texte admissible et le paquet est vide.

Le résultat Microsoft `2386bfba-dab9-4b14-8fda-e876f1aa71ad` a été relu à l'identique depuis l'API. Un exemple de preuve est le document `0364349988e94f9f33777d85a31e67c5469f9c3a1c37ace95ac4306fccb10fd2`, classé négatif avec un score de −0,858900 et une confiance de 0,879434. [Titre indexé par GDELT, publié par The Motley Fool](https://www.fool.com/investing/2026/11/26/tech-stock-sell-off-down-13-is-microsoft-a-buy-now/)

Les deux exécutions ont été persistées. L'API a relu leurs traces et filtré l'historique par ticker. La base contenait toujours 23 articles, 24 observations et les cinq mêmes prédictions avec leurs hachages et horodatages d'origine. L'intégrité SQLite a renvoyé `ok` et la vérification des clés étrangères n'a signalé aucune violation.

Les 49 tests automatisés ont réussi en 11,05 s, dont les 41 tests de référence. Les essais contrôlés ont simulé séparément les réponses amont pour vérifier le succès de la collecte, l'échec partiel, le maintien du délai HTTP 429, la seconde recherche par récence et l'arrêt après deux tours. La vérification réelle de cette phase porte sur les chemins en mode cache seul.
