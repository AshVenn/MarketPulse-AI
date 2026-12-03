# Index des captures du rapport

Les commandes partent de la racine de MarketPulse AI dans PowerShell. Les captures déjà présentes sont conservées. Cet index indique les trois vues essentielles pour documenter l'analyse de sentiment.

| Fichier | Légende |
| --- | --- |
| `05_configuration_finbert.png` | Configuration de l'architecture du modèle préentraîné FinBERT. |
| `06_classification_finbert.png` | Résultats de classification de FinBERT sur trois énoncés financiers synthétiques. |
| `07_agregation_sentiment.png` | Analyse et agrégation du sentiment des actualités financières réelles. |

Le dossier de référence est `docs/rapport/captures/03_analyse_sentiment/`. Les fichiers `05` et `06` existaient déjà lors de la vérification. Utiliser les commandes ci-dessous pour les reproduire en cas de besoin et conserver les originaux. La vue `07` reste à capturer.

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
