"""
tests/test_frontend.py : Tests unitaires Pytest pour l'interface web (Développeur B).

Vérifie l'affichage des 5 vues principales, la présence des 5 questions WHO-5,
l'avertissement médical obligatoire et la présentation du plan et de l'historique.
"""
import html as html_lib

import pytest
from django.urls import reverse

from evaluations.models import Evaluation, PlanPedagogique
from evaluations.views import QUESTIONS_WHO5


@pytest.mark.django_db
def test_affichage_vues_inscription_et_connexion(client):
    """Les pages d'inscription et de connexion s'affichent avec l'avertissement médical."""
    resp_inscription = client.get(reverse("comptes:inscription"))
    assert resp_inscription.status_code == 200
    contenu_insc = resp_inscription.content.decode("utf-8")
    assert "Créer un compte" in contenu_insc
    assert "Avertissement important" in contenu_insc

    url_connexion = f"{reverse('comptes:connexion')}?next=/evaluations/historique/"
    resp_connexion = client.get(url_connexion)
    assert resp_connexion.status_code == 200
    contenu_conn = resp_connexion.content.decode("utf-8")
    assert "Identifiant ou Email" in contenu_conn
    assert 'name="next" value="/evaluations/historique/"' in contenu_conn
    assert "Avertissement important" in contenu_conn


@pytest.mark.django_db
def test_affichage_questionnaire_who5_et_echelle(client, patient):
    """La vue questionnaire affiche les 5 questions WHO-5 et les 6 valeurs Likert (0 à 5)."""
    client.force_login(patient)
    response = client.get(reverse("evaluations:questionnaire"))
    assert response.status_code == 200

    html = html_lib.unescape(response.content.decode("utf-8"))
    for question in QUESTIONS_WHO5:
        assert question["texte"] in html

    for valeur in range(6):
        assert f'value="{valeur}"' in html

    assert "Avertissement important" in html
    assert "Déconnexion" in html


@pytest.mark.django_db
def test_affichage_page_resultats_plan_structure(client, patient):
    """La page résultats affiche le score WHO-5, l'analyse, l'avertissement et les 7 jours."""
    evaluation = Evaluation.objects.create(
        patient=patient,
        reponseQ1=4, reponseQ2=4, reponseQ3=3, reponseQ4=4, reponseQ5=5,
    )
    PlanPedagogique.objects.create(
        evaluation=evaluation,
        contenuTexte=(
            "Votre indice indique un bon équilibre.\n\n"
            "Jour 1 : Respiration — 5 minutes de cohérence cardiaque.\n"
            "Jour 2 : Marche — 20 minutes au grand air.\n"
            "Jour 3 : Sommeil — Couper les écrans avant de dormir.\n"
            "Jour 4 : Gratitude — Noter trois moments positifs.\n"
            "Jour 5 : Lien social — Échanger avec un proche.\n"
            "Jour 6 : Créativité — Écouter de la musique.\n"
            "Jour 7 : Bilan — Faire le point sur la semaine."
        ),
    )

    client.force_login(patient)
    response = client.get(reverse("evaluations:resultats", args=[evaluation.id]))
    assert response.status_code == 200

    html = response.content.decode("utf-8")
    assert "80" in html
    assert "20 / 25" in html
    assert "Qwen3-4B (Ollama)" in html
    assert "Avertissement de non-responsabilité médicale" in html
    assert "Jour 1" in html
    assert "Jour 7" in html
    assert "Votre indice indique un bon équilibre." in html


@pytest.mark.django_db
def test_affichage_page_resultats_mode_secours(client, patient):
    """Un plan de secours est signalé explicitement sur la page des résultats."""
    evaluation = Evaluation.objects.create(
        patient=patient,
        reponseQ1=2, reponseQ2=2, reponseQ3=2, reponseQ4=2, reponseQ5=2,
    )
    PlanPedagogique.objects.create(
        evaluation=evaluation,
        contenuTexte=(
            "### Plan Pédagogique de Bien-Être sur 7 Jours (Mode secours - LLM indisponible)\n\n"
            "Jour 1 : Respiration\nJour 2 : Marche\nJour 3 : Sommeil\n"
            "Jour 4 : Gratitude\nJour 5 : Lien social\nJour 6 : Pause\nJour 7 : Bilan"
        ),
    )

    client.force_login(patient)
    response = client.get(reverse("evaluations:resultats", args=[evaluation.id]))
    assert response.status_code == 200

    html = response.content.decode("utf-8")
    assert "Mode secours" in html
    assert "40" in html


@pytest.mark.django_db
def test_affichage_historique_vide_et_rempli(client, patient):
    """La page historique affiche un état vide puis la liste des évaluations du patient."""
    client.force_login(patient)

    resp_vide = client.get(reverse("evaluations:historique"))
    assert resp_vide.status_code == 200
    assert "Aucune évaluation enregistrée" in resp_vide.content.decode("utf-8")

    evaluation = Evaluation.objects.create(
        patient=patient,
        reponseQ1=5, reponseQ2=4, reponseQ3=4, reponseQ4=4, reponseQ5=3,
    )
    resp_rempli = client.get(reverse("evaluations:historique"))
    assert resp_rempli.status_code == 200

    html = resp_rempli.content.decode("utf-8")
    assert "20 / 25" in html
    assert "80 / 100" in html
    assert reverse("evaluations:resultats", args=[evaluation.id]) in html
