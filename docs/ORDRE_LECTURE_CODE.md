# Ordre de lecture du code

Lire les modules dans l'ordre d'une requête. Les chemins sont relatifs à `backend/app`, sauf indication.

| Étape | Fichiers et dépendances | À comprendre |
| --- | --- | --- |
| Démarrage | `main.py`, `config.py`, `database.py` | `create_app` relie les routes aux services. `initialize_database` active les clés étrangères et crée les tables manquantes. |
| Demande de collecte | `api/news.py`, `companies.py`, `schemas.py` | Validation du ticker, options et contrat HTTP. |
| Sources | `collectors/base.py`, `collectors/gdelt.py`, `collectors/sec_edgar.py` | Vérifier l'usage des clients HTTP, la cadence et ce que chaque source fournit réellement. |
| Préparation | `services/collection.py`, `services/preprocessing.py`, `news_repository.py` | Suivre `normalize_article` puis `save_documents`. Comprendre pertinence, URL canonique, déduplication et attribution. |
| Classification | `services/finbert.py`, `services/sentiment.py`, `sentiment_repository.py`, `sentiment_schemas.py` | Suivre `prediction_from_probabilities`, `score_records` et `summarize`. Comprendre softmax, score, couverture et réutilisation. |
| Orchestration | `api/agent.py`, `agents/state.py`, `agents/workflow.py`, `agents/repository.py` | Lire `build_graph` et remonter vers les fonctions de routage. Relier l'état et la trace à la branche réellement parcourue. |
| Synthèse | `api/reports.py`, `agents/synthesis_nodes.py`, `services/synthesis.py`, `services/ollama.py`, `report_repository.py` | Suivre `generate`, `build_prompt`, `validate_synthesis`, puis `finalize_report`. Comprendre la séparation entre chiffres vérifiés, texte généré et références. |
| Vérification | `backend/tests/test_agent.py`, `backend/tests/test_reports.py`, `backend/verify_synthesis.py` | Comparer les cas simulés, la sortie locale réelle et les résultats enregistrés. |

Pour la soutenance, maîtriser en priorité `services/collection.py`, `services/finbert.py`, `services/sentiment.py`, `agents/workflow.py`, `agents/synthesis_nodes.py` et `services/synthesis.py`. Les routes, la configuration et les dépôts expliquent comment cette logique est appelée et conservée. [Guide par concept](GUIDE_COMPREHENSION.md)
