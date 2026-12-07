# Index des captures du rapport

Les commandes partent de la racine de MarketPulse AI dans PowerShell. Les captures déjà présentes sont conservées. Cet index indique les vues essentielles pour documenter l'analyse de sentiment et l'orchestration.

## Phase 3 · Analyse du sentiment

| Fichier | Légende |
| --- | --- |
| `05_configuration_finbert.png` | Configuration de l'architecture du modèle préentraîné FinBERT. |
| `06_classification_finbert.png` | Résultats de classification de FinBERT sur trois énoncés financiers synthétiques. |
| `07_agregation_sentiment.png` | Analyse et agrégation du sentiment des actualités financières réelles. |

Le dossier de référence est `docs/rapport/captures/03_analyse_sentiment/`. Les fichiers `05`, `06` et `07` sont présents. Utiliser les commandes ci-dessous pour les reproduire en cas de besoin et conserver les originaux.

## 05 Configuration

```powershell
.\.venv\Scripts\python.exe -m backend.verify_finbert model
```

La sortie indique l'identifiant, la révision, l'architecture, le nombre de paramètres, les classes et le périphérique CPU.

## 06 Classification synthétique

```powershell
.\.venv\Scripts\python.exe -m backend.verify_finbert synthetic
```

La commande charge le modèle depuis le cache local et affiche les trois phrases avec les probabilités, la classe prédite, la confiance et le score.

## 07 Agrégation Microsoft

Dans le premier terminal, préparer la copie si nécessaire puis démarrer le backend avec cette base. La source contient les 23 documents réellement collectés lors de la phase 2.1.

```powershell
$sourceDb = 'data/phase2-1-verification/20261203T153916179564Z/live.sqlite3'
$sentimentDb = 'data/phase3-verification/finbert.sqlite3'
if (!(Test-Path $sentimentDb)) {
    .\.venv\Scripts\python.exe -m backend.verify_finbert copy-database $sourceDb $sentimentDb
}
$env:MARKETPULSE_DATABASE_PATH = (Resolve-Path $sentimentDb).Path
$env:HF_HUB_OFFLINE = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
```

Dans un second terminal, produire la vue compacte après le démarrage du serveur.

```powershell
$base = 'http://127.0.0.1:8000'
$analysis = Invoke-RestMethod -Method Post "$base/api/analyze/MSFT"
$s = $analysis.summary
[pscustomobject]@{
    Societe = $s.ticker
    Documents = $s.total_documents
    Eligibles = $s.eligible_documents
    Analyses = $s.scored_documents
    Positifs = $s.label_counts.positive
    Negatifs = $s.label_counts.negative
    Neutres = $s.label_counts.neutral
    Sentiment_moyen = '{0:F6}' -f $s.mean_sentiment
    Couverture = '{0:P0}' -f $s.coverage
    Avertissement = $s.insufficient_sample_warning
} | Format-List
```

La commande réutilise les prédictions déjà présentes sur la copie. Le [rapport d'expériences](RESULTATS_EXPERIMENTAUX.md) conserve les résultats et mesures sans requérir d'autres captures.

## Phase 4 · Orchestration agentique

Les deux captures historiques sont conservées dans `docs/rapport/captures/04_orchestration_agentique/`. Le diagramme généré depuis la phase 5 contient aussi la branche optionnelle de synthèse.

| Fichier | Légende |
| --- | --- |
| `08_graphe_langgraph.png` | Graphe d'orchestration agentique et transitions conditionnelles du système MarketPulse AI. |
| `09_execution_agent.png` | Trace d'exécution du workflow agentique et justification des décisions prises en fonction des données disponibles. |

### 08 Graphe compilé

```powershell
.\.venv\Scripts\python.exe -m backend.export_agent_graph
code docs/agent-workflow.md
```

Dans VS Code, appuyer sur `Ctrl+Shift+V` pour ouvrir l'aperçu Markdown et afficher le diagramme. Capturer le graphe entier, avec les transitions conditionnelles en pointillés. L'aperçu Mermaid est intégré à la version 1.148.0 vérifiée sur ce poste et le fichier est généré à partir du graphe compilé. [Aperçu Mermaid de VS Code](https://code.visualstudio.com/docs/languages/markdown#_mermaid-diagram-rendering)

### 09 Exécution Microsoft depuis le cache

Dans le premier terminal, démarrer le backend avec la copie de la base contenant les cinq prédictions FinBERT réelles.

```powershell
$sourceDb = 'data/phase3-verification/finbert.sqlite3'
$agentDb = 'data/phase4-verification/agent.sqlite3'
if (!(Test-Path $agentDb)) {
    .\.venv\Scripts\python.exe -m backend.verify_finbert copy-database $sourceDb $agentDb
}
$env:MARKETPULSE_DATABASE_PATH = (Resolve-Path $agentDb).Path
$env:HF_HUB_OFFLINE = '1'
$env:LANGSMITH_TRACING = 'false'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Dans un second terminal, exécuter le graphe en mode cache seul et afficher la trace compacte.

```powershell
$base = 'http://127.0.0.1:8000'
$r = Invoke-RestMethod -Method Post "$base/api/agent/run/MSFT?collection_mode=cached_only&lookback_days=45&max_documents=25"
$q = $r.evidence_quality
"$($r.ticker) | Statut : $($r.status) | Tours de collecte : $($r.collection_rounds.Count)"
"Stock : $($q.available_documents) | Admissibles : $($q.eligible_documents) | Classes : $($q.scored_documents) / $($q.minimum_sample) | Editeurs : $($q.scored_publishers)"
"Couverture : $('{0:P0}' -f $q.eligible_document_coverage) | Citations : $($r.evidence.documents.Count)"
$r.trace | Format-Table node, decision, reason -Wrap -AutoSize
$r.warnings | ForEach-Object { "Avertissement : $_" }
```

La fenêtre de 45 jours est calculée au moment de l'exécution. Le résultat expérimental original est également conservé dans la copie SQLite et peut être relu par son identifiant historique.

```powershell
Invoke-RestMethod "$base/api/agent/runs/2386bfba-dab9-4b14-8fda-e876f1aa71ad"
```

## Phase 5 · Synthèse locale

Dossier `docs/rapport/captures/05_synthese_llm/`.

| Fichier | Légende | État |
| --- | --- | --- |
| `10_inference_locale_qwen3.png` | Exécution locale du modèle génératif Qwen3 via Ollama et mesure des performances d'inférence. | Capture préliminaire présente et conservée. |
| `11_synthese_financiere.png` | Synthèse financière générée automatiquement à partir des résultats de FinBERT et des sources collectées. | À prendre sur le rapport Microsoft enregistré. |

Vérifier le serveur et le modèle dans PowerShell. Si le serveur est arrêté, le démarrer dans ce terminal.

```powershell
$ollamaExe = (Get-Command ollama -ErrorAction SilentlyContinue).Source
if (!$ollamaExe) { $ollamaExe = Join-Path $env:LOCALAPPDATA 'Programs/Ollama/ollama.exe' }
& $ollamaExe --version
& $ollamaExe list
try {
    Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3 -ErrorAction Stop
} catch {
    $env:OLLAMA_NO_CLOUD = '1'
    & $ollamaExe serve
}
```

Depuis la racine, ouvrir un autre terminal pour le backend.

```powershell
$phase5Db = 'data/phase5-verification/synthesis.sqlite3'
if (!(Test-Path $phase5Db)) {
    .\.venv\Scripts\python.exe -m backend.verify_finbert copy-database 'data/phase4-verification/agent.sqlite3' $phase5Db
}
$env:MARKETPULSE_DATABASE_PATH = (Resolve-Path $phase5Db).Path
$env:HF_HUB_OFFLINE = '1'
$env:LANGSMITH_TRACING = 'false'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Dans un dernier terminal, relire le rapport Microsoft validé pendant l'expérience. Si la base vient d'être copiée, générer d'abord un rapport sur les preuves historiques et vérifier qu'il affiche les états `generated` et `passed`.

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m backend.verify_synthesis --report-id b08dab40-76ce-40a8-ae32-3aad7e4590e8
```

Pour générer un rapport à partir d'une copie fraîche, utiliser la commande suivante. Le texte peut varier d'une génération à l'autre.

```powershell
.\.venv\Scripts\python.exe -m backend.verify_synthesis --run-id 2386bfba-dab9-4b14-8fda-e876f1aa71ad
```

Capturer le bloc affichant Microsoft, le modèle et son digest, la période d'origine, le score et sa couverture, le texte français, les références, les limites et la validation. Les mesures de la phase 5 figurent dans le [rapport d'expériences](RESULTATS_EXPERIMENTAUX.md).
