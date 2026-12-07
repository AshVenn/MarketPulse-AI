# Journal technique

## 3 décembre 2026 · Phase 3

- Le poste vérifié utilise Windows, Python 3.11.9, un Intel Core i5-11400H de 11e génération et 15,84 Gio de RAM utilisable. `nvidia-smi` détecte une GeForce RTX 3050 Ti Laptop avec 4 096 Mio. PyTorch utilise le CPU et signale CUDA indisponible dans cette installation.
- Les imports PyTorch `2.15.0+cpu`, Transformers `5.25.1`, safetensors `0.8.0` et `huggingface-hub` `2.5.0` ont été vérifiés. Le snapshot local comportait déjà le fichier safetensors de 437 965 908 octets et les fichiers du tokenizer. Cette phase a réutilisé les dépendances et les poids présents.
- L'inférence emploie le commit `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`, la configuration d'étiquettes du modèle et une limite de 128 jetons avec des lots de huit par défaut. La préparation initiale du modèle utilise un verrou par processus. Les scores du rapport proviennent de l'inférence locale avec `HF_HUB_OFFLINE=1`. [Licence des poids CC BY-NC-SA 4.0](https://huggingface.co/ProsusAI/finbert#model-weights-license)
- SQLite garde les probabilités et le SHA-256 de `sentiment_text`. La clé de prédiction associe le document, le modèle, sa révision et le hachage du texte. L'agrégation relit uniquement le score en vigueur pour ce texte, cette révision et la limite de jetons active. Un recalcul forcé met la prédiction à jour sans ajouter un doublon.
- La base de la phase 2.1 est `data/phase2-1-verification/20261203T153916179564Z/live.sqlite3`. La commande de sauvegarde SQLite l'a lue en mode lecture seule et a créé `data/phase3-verification/finbert.sqlite3` pour les essais. La vérification HTTP a utilisé cette copie.
- Les tests automatisés simulent l'inférence. Les trois phrases synthétiques, les titres réellement collectés et les relevés HTTP proviennent d'une exécution séparée. [Résultats expérimentaux](RESULTATS_EXPERIMENTAUX.md)

## 3 décembre 2026 · Phase 4

- LangGraph `1.2.25` était déjà installé dans `.venv`. `pip check` a confirmé la compatibilité et les 41 tests de référence ont réussi avant les modifications.
- Le `StateGraph` injecte les services dans son contexte et utilise un état typé. La stratégie est adaptative et fondée sur des règles. Le mode cache seul est le défaut. Le mode automatique autorise un premier tour puis une recherche GDELT par récence si le premier tour GDELT a réussi et que la couverture admissible reste insuffisante.
- Les clients existants conservent leurs délais, leur cadence et leur budget de tentatives. Dans le graphe, HTTP 429 termine immédiatement la tentative du canal et applique le délai `Retry-After` ou le délai local. La trace signale la décision de poursuivre avec les données disponibles.
- SQLite enregistre les exécutions dans `agent_runs`. Les données de la phase 3 proviennent de `data/phase3-verification/finbert.sqlite3`, copiée en lecture seule vers `data/phase4-verification/agent.sqlite3`. Les traces restent locales et l'exécution désactive explicitement LangSmith.
- Le diagramme exporté provient de `get_graph().draw_mermaid()` sur le graphe compilé. La version locale de VS Code est 1.148.0. La procédure de rendu utilise son aperçu Markdown intégré. [Index des captures](INDEX_CAPTURES.md)

## 7 décembre 2026 · Phase 5

- Le point de départ sur `main` était `5c9cd5d`. Les 49 tests de référence ont réussi, puis les 49 tests ont réussi après le refactoring. Le document OpenAPI était identique avant l'ajout de la phase 5, et les requêtes HTTP en cache ont réutilisé les cinq prédictions Microsoft.
- Les annotations ordinaires ont été retirées des fonctions internes. Les modèles Pydantic, les paramètres FastAPI, les champs dataclass et le contexte LangGraph gardent leurs déclarations nécessaires. Le protocole abstrait des collecteurs a été supprimé. Les clients HTTP et le modèle FinBERT conservent leur état utile.
- La sauvegarde SQLite a lu `data/phase4-verification/agent.sqlite3` en lecture seule et écrit `data/phase5-verification/synthesis.sqlite3`. L'identifiant Microsoft historique conserve les dates du dossier. Les exécutions et rapports de vérification restent locaux.
- Ollama `0.40.21` expose sur la boucle locale `qwen3:4b-instruct`, GGUF `Q4_K_M`. Le plateau local contenait déjà les poids. Aucun composant ni poids supplémentaire n'a été installé. [Fiche Ollama du modèle](https://ollama.com/library/qwen3:4b-instruct)
- La route peut reprendre directement une exécution historique. La branche facultative du graphe enregistre d'abord le dossier de preuves, puis demande un JSON au modèle. Le code valide les champs et identifiants, résout les URL depuis le dossier et rattache les chiffres vérifiés. Après un rejet, une seule réparation est autorisée.
- La synthèse Microsoft retenue a réussi au premier essai avec le prompt final. Les chiffres étaient balisés `display_only` dans l'entrée du modèle et joints au rapport par Python. Deux constats renvoient aux preuves d'origine. Tesla a suivi la sortie sans synthèse. L'essai de capture 11 a relu le rapport sur le port 8000 avec le formateur du projet. [Résultats expérimentaux](RESULTATS_EXPERIMENTAUX.md)
