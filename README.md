# WellMind-Lab — Mini-Projet Système de Santé

Application web développée avec Django permettant de répondre au questionnaire WHO-5 de l'OMS, de calculer automatiquement le score de bien-être sur 100, de consulter un plan pédagogique de bien-être sur 7 jours généré par un LLM local et de suivre son historique.

## Installation et lancement

Décompressez l'archive `.zip`, ouvrez un terminal dans le dossier du projet (`Mini-Projet_Systeme_de_Sante`), puis exécutez les commandes correspondant à votre système :

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Une fois le serveur démarré, ouvrez votre navigateur à l'adresse : http://127.0.0.1:8000/


## Tests automatisés (Pytest)

Avec l'environnement virtuel activé, lancez :

```bash
pytest -v
```
