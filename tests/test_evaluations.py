"""
tests/test_evaluations.py : Tests Pytest pour l'algorithme de calcul du score WHO-5.

Exigences vérifiées :
- Score brut = somme des 5 réponses (0 à 25).
- Score WHO-5 = 4 × somme des 5 réponses (0 à 100).
- Rejet des valeurs manquantes, non entières ou hors [0, 5] (modèle, formulaire et vue).
- Recalcul forcé côté serveur (anti-falsification).
"""
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from evaluations.forms import QuestionnaireWHO5Form
from evaluations.models import Evaluation, PlanPedagogique


@pytest.mark.parametrize(
    'reponses, score_brut_attendu, score_100_attendu',
    [
        ((0, 0, 0, 0, 0), 0, 0),      # Minimum absolu
        ((5, 5, 5, 5, 5), 25, 100),   # Maximum absolu
        ((4, 3, 4, 3, 4), 18, 72),    # Cas nominal
        ((5, 4, 3, 2, 1), 15, 60),    # Décroissant
        ((1, 0, 2, 1, 0), 4, 16),     # Score bas
    ],
)
def test_formule_score_who5(patient, reponses, score_brut_attendu, score_100_attendu):
    """Vérifie scoreBrut = somme(r1..r5) et scoreSur100 = 4 × somme(r1..r5)."""
    q1, q2, q3, q4, q5 = reponses
    eval_obj = Evaluation(
        patient=patient,
        reponseQ1=q1,
        reponseQ2=q2,
        reponseQ3=q3,
        reponseQ4=q4,
        reponseQ5=q5,
    )
    assert eval_obj.calculerScoreTotal() == score_brut_attendu
    assert eval_obj.calculerScoreSur100() == score_100_attendu


@pytest.mark.django_db
def test_sauvegarde_recalcule_et_empeche_falsification_score(patient):
    """save() recalcule toujours les scores côté serveur même si on passe un score faux."""
    eval_obj = Evaluation.objects.create(
        patient=patient,
        reponseQ1=5,
        reponseQ2=4,
        reponseQ3=3,
        reponseQ4=2,
        reponseQ5=1,
        scoreBrut=25,      # Tentative de falsification
        scoreSur100=100,   # Tentative de falsification
    )
    assert eval_obj.scoreBrut == 15
    assert eval_obj.scoreSur100 == 60

    # Recalcul automatique après modification d'une réponse
    eval_obj.reponseQ5 = 5  # Somme = 19 -> 76/100
    eval_obj.save()
    eval_obj.refresh_from_db()
    assert eval_obj.scoreBrut == 19
    assert eval_obj.scoreSur100 == 76


@pytest.mark.django_db
@pytest.mark.parametrize('valeur_invalide', [-1, 6, 99, None])
def test_modele_rejette_reponses_hors_bornes(patient, valeur_invalide):
    """Toute réponse < 0, > 5 ou None est rejetée avant sauvegarde."""
    eval_invalide = Evaluation(
        patient=patient,
        reponseQ1=valeur_invalide,
        reponseQ2=3,
        reponseQ3=3,
        reponseQ4=3,
        reponseQ5=3,
    )
    with pytest.raises(ValidationError):
        eval_invalide.save()


@pytest.mark.parametrize(
    'donnees, valide',
    [
        ({'q1': '0', 'q2': '1', 'q3': '2', 'q4': '4', 'q5': '5'}, True),
        ({'q1': '3', 'q2': '3', 'q3': '3', 'q4': '3'}, False),          # Question manquante
        ({'q1': '-1', 'q2': '3', 'q3': '3', 'q4': '3', 'q5': '3'}, False),
        ({'q1': '6', 'q2': '3', 'q3': '3', 'q4': '3', 'q5': '3'}, False),
        ({'q1': 'abc', 'q2': '3', 'q3': '3', 'q4': '3', 'q5': '3'}, False),
    ],
)
def test_formulaire_who5_validation(donnees, valide):
    """Le formulaire QuestionnaireWHO5Form accepte uniquement 5 entiers dans [0, 5]."""
    form = QuestionnaireWHO5Form(data=donnees)
    assert form.is_valid() is valide


@pytest.mark.django_db
@patch(
    'evaluations.views.ServiceIA_Ollama.genererPlan7Jours',
    return_value="Jour 1 : Respiration\nJour 2 : Marche",
)
def test_vue_questionnaire_calcule_score_et_cree_plan(mock_ia, client, patient):
    """Un POST valide calcule 4 × somme côté serveur et transmet ce score au service IA."""
    client.force_login(patient)
    response = client.post(
        reverse('evaluations:questionnaire'),
        {
            'q1': '5',
            'q2': '4',
            'q3': '3',
            'q4': '2',
            'q5': '1',
            'scoreSur100': '100',  # Ignoré côté serveur
        },
    )
    assert response.status_code == 302
    assert Evaluation.objects.count() == 1
    assert PlanPedagogique.objects.count() == 1

    eval_creee = Evaluation.objects.first()
    assert eval_creee.scoreBrut == 15
    assert eval_creee.scoreSur100 == 60
    mock_ia.assert_called_once_with(60)


@pytest.mark.django_db
def test_vue_questionnaire_rejette_requete_trafiquee(client, patient):
    """Un POST avec une réponse hors bornes renvoie 400 et n'enregistre rien en base."""
    client.force_login(patient)
    response = client.post(
        reverse('evaluations:questionnaire'),
        {'q1': '6', 'q2': '3', 'q3': '3', 'q4': '3', 'q5': '3'},
    )
    assert response.status_code == 400
    assert Evaluation.objects.count() == 0