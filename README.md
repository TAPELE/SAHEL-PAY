# 🌾 SAHEL PAY & AGRIFINANCE

Solution Fintech MVP pour les agriculteurs, éleveurs, commerçants et groupes de tontines de l'Extrême-Nord Cameroun (Maroua).

---

## 🚀 Lancement en Local

### Prérequis
- Python 3.9 ou supérieur
- pip (gestionnaire de paquets Python)

### Étapes

```bash
# 1. Cloner ou télécharger les 3 fichiers (app.py, database.py, utils.py)
#    dans un même dossier, ex: sahel_pay/

cd sahel_pay/

# 2. (Recommandé) Créer un environnement virtuel
python -m venv venv
source venv/bin/activate        # Linux / Mac
# OU
venv\Scripts\activate           # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Lancer l'application
streamlit run app.py
```

L'application s'ouvre automatiquement sur `http://localhost:8501`

---

## 🔐 Connexion Administrateur

Mot de passe admin : **`saheladmin2025`**

Entrez-le dans la barre latérale gauche pour accéder aux fonctions admin :
- Validation et décaissement des crédits
- Dashboard financier complet
- Ouverture/fermeture de la saison de retrait
- Export des rapports Excel

---

## ☁️ Déploiement Gratuit sur Streamlit Cloud

### Étape 1 : Créer un dépôt GitHub
```bash
git init
git add .
git commit -m "Initial SAHEL PAY MVP"
git branch -M main
git remote add origin https://github.com/VOTRE_NOM/sahel-pay.git
git push -u origin main
```

### Étape 2 : Déployer sur Streamlit Cloud
1. Aller sur **https://share.streamlit.io**
2. Cliquer **"New app"**
3. Connecter votre compte GitHub
4. Sélectionner votre dépôt `sahel-pay`
5. Fichier principal : `app.py`
6. Cliquer **"Deploy!"**

✅ Votre application sera disponible en quelques minutes sur une URL publique.

---

## 📁 Structure des Fichiers

```
sahel_pay/
├── app.py          # Interface Streamlit (toute l'UI)
├── database.py     # Base de données SQLite + toutes les requêtes
├── utils.py        # Utilitaires : formatage, PDF, Excel, CSS, USSD, WhatsApp
├── requirements.txt
├── README.md
└── sahel_pay.db    # Créé automatiquement au premier lancement
```

---

## 🌾 Modules Disponibles

| Module | Description |
|--------|-------------|
| 👥 Membres & KYC | Inscription, profil, solde |
| 🌾 Épargne Récolte | Dépôts hebdomadaires, retrait saisonnier |
| 🤝 Tontine Digitale | Groupes, cotisations, commission, PDF |
| 💳 Crédit Agricole | Plafond 2x épargne, différé 3 mois, échéancier |
| 🐄 Crédit Élevage | Bovin/Ovin/Caprin/Volaille, remboursement fin cycle |
| 🛒 Paiement Marché | Virement membres, paiement fournisseurs |
| 📟 Simulateur USSD | Menu *123# textuel interactif |
| 💬 Simulateur WhatsApp | Chat bot avec commandes prédéfinies |
| 📊 Dashboard Admin | KPIs, graphiques Plotly, alertes retards, export Excel |

---

## 💡 Migration vers PostgreSQL (futur)

Le code est conçu pour faciliter la migration. Il suffit de remplacer dans `database.py` :

```python
# AVANT (SQLite)
conn = sqlite3.connect("sahel_pay.db")

# APRÈS (PostgreSQL)
import psycopg2
conn = psycopg2.connect("postgresql://user:password@host/dbname")
```

---

## 📞 Support

Plateforme développée pour l'inclusion financière en zones rurales sahéliennes.
Stack : Python · Streamlit · SQLite · Plotly · ReportLab · Pandas
