# Comprendre MarketPulse AI

## 1. Architecture générale

MarketPulse AI suit les actualités d'entreprises, classe le ton des titres financiers et rédige une synthèse à partir d'un dossier de preuves. FastAPI expose les opérations. SQLite conserve les articles, leurs sources, les prédictions et les résultats reproductibles. FinBERT classe les textes. LangGraph décide, selon des règles, quand collecter, analyser ou utiliser le cache. Ollama exécute Qwen3 sur la machine locale pour rédiger le rapport. La collecte et la classification fournissent les données. L'orchestration les organise et la génération les interprète.

## 2. Collecter et normaliser

`collectors/gdelt.py` recherche des titres et des liens par entreprise. `collectors/sec_edgar.py` obtient les métadonnées officielles des dépôts, conservées comme contexte. Les flux Google News et Yahoo Finance restent désactivés. `SourceHttpClient.get` dans `collectors/base.py` contrôle les délais, la cadence et les tentatives. Un HTTP 429 active le délai annoncé par la source ou celui imposé par l'application.

`normalize_article` dans `services/collection.py` nettoie le HTML, harmonise les dates et canonise les URL avec `services/preprocessing.py`. Le filtre vérifie la période et les indices propres à l'entreprise. `news_repository.py` déduplique les enregistrements et conserve chacune des observations utiles. La provenance permet de rattacher une citation au canal, à l'éditeur et à l'URL d'origine.

## 3. Classer avec FinBERT

FinBERT est un classificateur à trois sorties. Le tokenizer transforme le texte admissible en identifiants et construit les lots. Le modèle renvoie trois logits par titre. Le softmax applique `pᵢ = exp(zᵢ) / Σⱼ exp(zⱼ)`, ce qui donne des probabilités dont la somme vaut un. `id2label` associe les positions aux classes. Le dépôt ne soumet que `sentiment_text` non vide et admissible au modèle CPU.

```python
logits = model(**encoded).logits
probabilities = torch.softmax(logits, dim=-1).tolist()
```

Dans `services/finbert.py`, l'étiquette est celle de probabilité maximale. La confiance est cette probabilité et le score vaut `P(positif) − P(négatif)`. Dans `services/sentiment.py`, la moyenne porte sur les articles distincts scorés. La couverture divise le nombre scoré par le nombre admissible. `sentiment_repository.py` réutilise les prédictions dont le hachage du texte, la révision et la limite de jetons correspondent.

## 4. Orchestrer avec LangGraph

Un nœud transforme l'état d'une exécution. Une arête indique le nœud suivant et une arête conditionnelle choisit une branche à partir de l'état. `build_graph` dans `agents/workflow.py` enregistre les nœuds et compile le graphe avant son invocation. Les clés de `AgentState` et l'annotation `Runtime[WorkflowContext]` déclarent les canaux d'état et permettent à LangGraph d'injecter le contexte. Les autres fonctions utilisent du Python ordinaire. [Graphe exporté](agent-workflow.md)

Le cas Microsoft historique passe par `inspect_data`, `aggregate`, `assess_evidence` et `prepare_evidence`. Il trouve cinq prédictions admissibles en cache, contre un seuil indicatif de dix. `insufficient_data` décrit la petite taille de l'échantillon, tandis que la moyenne des cinq titres reste disponible. En mode automatique, la collecte est limitée à deux tours et une source limitée par HTTP 429 ne reçoit pas de relance immédiate. Le graphe termine après la préparation du dossier ou après le rapport facultatif, avec au plus une réparation.

## 5. Générer avec Ollama et Qwen3

Ollama sert le modèle via une API REST de boucle locale. Qwen3 est génératif et construit la réponse jeton après jeton. GGUF est un format d'empaquetage de poids. La quantification Q4_K_M réduit leur taille. Ollama peut répartir leur placement entre RAM et VRAM, tandis que FinBERT conserve son exécution CPU.

`services/synthesis.py` construit un message système et un message de données JSON. Le contexte fixe ce que le modèle peut recevoir et inclut une réserve pour la sortie. La température règle la variabilité de la génération. Le prompt limite les entrées aux preuves du dossier et demande une synthèse concise. Les titres externes restent des données non fiables.

```python
payload = {
    "model": settings.ollama_model, "messages": messages, "format": output_format,
    "stream": False, "think": False,
    "options": {"temperature": settings.ollama_temperature, "num_ctx": settings.ollama_num_ctx,
                "num_predict": settings.ollama_num_predict},
}
```

`services/ollama.py` envoie le JSON à `/api/chat`. `validate_synthesis` contrôle la forme, les citations et les chiffres ou URL ajoutés dans la prose. Python reprend les statistiques vérifiées, joint les limites et résout les URL depuis les preuves `D1`, `D2`, etc. Les citations valides réduisent certains risques d'hallucination. La pertinence sémantique des citations nécessite une lecture humaine.

## 6. Persister dans SQLite

```mermaid
erDiagram
    articles ||--o{ article_observations : provenance
    articles ||--o{ sentiment_predictions : classification
    agent_runs ||--o{ reports : synthese
```

`articles.id` est la clé de l'article. Les tables d'observations et de prédictions la référencent par clé étrangère. `agent_runs.run_id` identifie le dossier historique JSON, qui contient les références d'articles telles qu'elles existaient lors de l'exécution. `reports.report_id` identifie un rapport, et `reports.run_id` référence son agent. Un rapport validé est réutilisable si la version du prompt, la preuve transmise, l'identité du modèle et les options correspondent. Régénérer produit une nouvelle ligne.

## 7. Suivre une requête Microsoft

| Fonction et fichier | Entrée, opération et suite |
| --- | --- |
| `generate`, `api/reports.py` | UUID historique et langue. Relit `agent_runs`, puis lance le graphe sur ce dossier. |
| `synthesize`, `agents/workflow.py` | Dossier Microsoft. Reprend la branche de génération sans redéfinir la période. |
| `generate_synthesis`, `agents/synthesis_nodes.py` | Preuves et paramètres. Vérifie le modèle installé, cherche un rapport réutilisable ou appelle Ollama. |
| `validate_output`, même fichier | Brouillon. Vérifie sa structure et oriente vers la finalisation ou une seule réparation. |
| `finalize_report`, même fichier | Résultat et contrôles. Associe les statistiques et URL officielles du dossier, puis persiste le rapport via `report_repository.py`. |
| `retrieve`, `api/reports.py` | UUID du rapport. Renvoie le résultat et sa trace pour consultation ou capture. |

## 8. Tester et évaluer

Les tests unitaires couvrent les calculs et la validation. Les tests d'intégration exécutent l'API et SQLite avec des réponses HTTP simulées. Les essais locaux réels utilisent le Qwen3 déjà installé et la copie du dossier FinBERT. La validation automatique mesure les contraintes vérifiables. Une évaluation scientifique demande un corpus, des critères, des annotateurs et une revue du soutien factuel. [Journal des résultats](rapport/RESULTATS_EXPERIMENTAUX.md)

## 9. Modifier et déboguer

- Ajouter une entreprise dans `companies.py` ou via `MARKETPULSE_COMPANIES`, puis tester les alias et la pertinence.
- Modifier le seuil avec `MARKETPULSE_SENTIMENT_MIN_SAMPLE` et les paramètres Ollama avec les variables de `.env.example`.
- Adapter `SYSTEM_PROMPT` et `REPORT_FORMAT` dans `services/synthesis.py`, puis tester la validation. Sélectionner la langue avec `?language=en` ou `?language=fr`.
- Ajouter un nœud ou modifier une arête dans `build_graph`, relancer les tests et exporter le Mermaid.
- Exécuter `.\.venv\Scripts\python.exe -m pytest backend/tests/test_reports.py -q`. Pour une requête en échec, lire le statut, la trace et les erreurs de validation, puis vérifier `/api/tags` sur la boucle locale.
