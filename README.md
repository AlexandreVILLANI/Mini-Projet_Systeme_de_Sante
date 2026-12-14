# WellMind-Lab — Mini-Projet Système de Santé (TP2)

Application web développée avec **Django** permettant aux utilisateurs de créer un compte, de répondre au questionnaire officiel **WHO-5** de l'OMS, de calculer automatiquement leur indice de bien-être sur 100 et de recevoir une analyse ainsi qu'un **plan pédagogique de bien-être sur 7 jours** généré localement par un modèle LLM open source (**Qwen3-4B** via **Ollama**).

> **Avertissement médical obligatoire :** Cette application est réalisée uniquement à des fins éducatives avec des données fictives. Elle ne pose aucun diagnostic médical et ne propose aucun traitement thérapeutique.

---

## Fonctionnalités principales

- **Authentification & Gestion des comptes (`comptes/`)** :
  - Inscription sécurisée (rôle `PATIENT` forcé à l'inscription, unicité de l'email, mots de passe hachés en PBKDF2-SHA256).
  - Connexion par identifiant ou adresse email, sessions sécurisées et déconnexion par `POST`.
  - Espace d'administration dédié (`Administrateur`) pour lister, créer, modifier et supprimer des comptes, ainsi que l'interface `/admin/` Django.
- **Évaluation WHO-5 & Suivi (`evaluations/`)** :
  - Questionnaire officiel OMS à 5 questions (échelle de Likert de `0` à `5`), validation stricte côté serveur.
  - Calcul automatique côté serveur : `scoreBrut = somme(Q1..Q5)` (0 à 25) et `scoreSur100 = scoreBrut × 4` (0 à 100).
  - Historique personnel des évaluations avec cloisonnement strict des données par patient (protection anti-IDOR et en-têtes anti-cache).
- **Intégration LLM local & Garde-fous (`evaluations/services.py`)** :
  - Connexion à l'API REST locale d'**Ollama** (`http://localhost:11434/api/generate`) avec le modèle `qwen3:4b`.
  - **Réponse de secours (fallback)** automatique si Ollama est arrêté, indisponible ou en timeout.
  - **Filtre médical strict** (prompt système + filtrage post-génération) bloquant tout diagnostic clinique ou prescription médicamenteuse.

---

## Prérequis

- **Python 3.11+**
- **Ollama** installé localement avec le modèle `qwen3:4b` (facultatif pour démarrer le site grâce au mode secours, mais requis pour la génération IA réelle).

### Installer et démarrer Ollama + Qwen3-4B

```bash
# Télécharger le modèle (une seule fois)
ollama pull qwen3:4b

# Démarrer le serveur local Ollama (port 11434)
ollama serve
```

---

## Installation et lancement

Ouvrez un terminal dans le dossier du projet (`Mini-Projet_Systeme_de_Sante`), puis exécutez les commandes correspondant à votre système :

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Windows (PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Une fois le serveur démarré, ouvrez votre navigateur à l'adresse : **http://127.0.0.1:8000/**

---

## Tests automatisés (Pytest)

Avec l'environnement virtuel activé, lancez l'ensemble de la suite de tests (base de données, authentification/sécurité, calcul WHO-5, vues web frontend et service IA/fallback) :

```bash
pytest -v
```

---

## Architecture du projet

```text
Mini-Projet_Systeme_de_Sante/
├── comptes/             # Modèles CustomUser/Patient/Administrateur, formulaires, vues auth & gestion admin
├── evaluations/         # Modèles Evaluation/PlanPedagogique, questionnaire WHO-5, ServiceIA_Ollama
├── templates/           # Templates HTML Bootstrap 5 (base, comptes, évaluations)
├── static/              # Feuilles de style CSS et scripts JS
├── tests/               # Suite Pytest (test_database, test_auth, test_evaluations, test_frontend, test_ia)
├── wellmind/            # Configuration centrale Django (settings, urls, wsgi/asgi)
├── conftest.py          # Fixtures globales Pytest
├── pytest.ini           # Configuration Pytest-Django
└── requirements.txt     # Dépendances Python
```
