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
