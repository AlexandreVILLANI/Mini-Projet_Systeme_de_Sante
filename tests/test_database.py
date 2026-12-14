"""
tests/test_database.py : Tests Pytest de la logique base de données (ORM & contraintes).
"""
import pytest
from django.db import IntegrityError, transaction

from comptes.models import Administrateur, CustomUser, Patient
from evaluations.models import Evaluation, PlanPedagogique


@pytest.mark.django_db
def test_unicite_et_normalisation_email(patient):
    """L'email est normalisé en minuscules et strictement unique en base."""
    assert patient.email == 'alice@wellmind.fr'

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            CustomUser.objects.create_user(
                username='doublon_email',
                email='  ALICE@WELLMIND.FR  ',
                password='WellMind#2026!',
            )


@pytest.mark.django_db
def test_synchronisation_role_et_droits_staff(patient, admin_user):
    """Un Patient n'est jamais staff ; un Administrateur reçoit is_staff=True."""
    assert patient.est_patient() is True
    assert patient.est_admin() is False
    assert patient.is_staff is False

    assert admin_user.est_admin() is True
    assert admin_user.est_patient() is False
    assert admin_user.is_staff is True


@pytest.mark.django_db
def test_relations_patient_evaluations_et_plan(patient):
    """Vérifie la relation 1..N (Patient -> Evaluation) et 1..1 (Evaluation -> Plan)."""
    proxy_patient = Patient.objects.get(pk=patient.pk)

    eval_1 = proxy_patient.repondreQuestionnaire(3, 3, 3, 3, 3)
    eval_2 = proxy_patient.repondreQuestionnaire(5, 4, 5, 4, 5)

    historique = list(proxy_patient.consulterHistorique())
    assert len(historique) == 2
    assert set(historique) == {eval_1, eval_2}

    plan = PlanPedagogique.objects.create(
        evaluation=eval_1,
        contenuTexte="Jour 1 : Respiration calme.",
        avertissementMedical="   ",  # Doit être remplacé automatiquement
    )
    assert plan.avertissementMedical == PlanPedagogique.AVERTISSEMENT_PAR_DEFAUT
    assert PlanPedagogique.AVERTISSEMENT_PAR_DEFAUT in plan.afficherPlan()
    assert proxy_patient.consulterPlan(eval_1.id) == plan

    # Relation OneToOne : impossible de créer un second plan pour la même évaluation
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            PlanPedagogique.objects.create(
                evaluation=eval_1,
                contenuTexte="Doublon interdit",
            )


@pytest.mark.django_db
def test_suppression_en_cascade_patient(patient):
    """Supprimer un patient supprime aussi ses évaluations et ses plans (CASCADE)."""
    evaluation = Evaluation.objects.create(
        patient=patient,
        reponseQ1=4, reponseQ2=4, reponseQ3=4, reponseQ4=4, reponseQ5=4,
    )
    PlanPedagogique.objects.create(
        evaluation=evaluation,
        contenuTexte="Plan de test",
    )

    patient.delete()

    assert Evaluation.objects.count() == 0
    assert PlanPedagogique.objects.count() == 0


@pytest.mark.django_db
def test_operations_metier_administrateur_et_garde_fous(admin_user, patient):
    """Vérifie CRUD Administrateur, refus pour un Patient et interdiction d'auto-suppression."""
    admin_proxy = Administrateur.objects.get(pk=admin_user.pk)

    # Un Patient ne peut pas utiliser les méthodes d'administration
    faux_admin = Administrateur.objects.get(pk=patient.pk)
    with pytest.raises(PermissionError):
        faux_admin.listerComptes()

    # Ajout d'un compte avec hachage garanti du mot de passe
    nouveau = CustomUser(
        username='charlie',
        email='charlie@wellmind.fr',
        first_name='Charlie',
        last_name='Test',
        role=CustomUser.Role.PATIENT,
    )
    admin_proxy.ajouterCompte(nouveau, mot_de_passe='Charlie#2026!')
    assert nouveau.password != 'Charlie#2026!'
    assert nouveau.check_password('Charlie#2026!') is True
    assert admin_proxy.listerComptes().count() == 3

    # Interdiction d'auto-suppression
    with pytest.raises(ValueError):
        admin_proxy.supprimerCompte(admin_user.pk)

    # Suppression d'un autre compte autorisée
    admin_proxy.supprimerCompte(nouveau.pk)
    assert CustomUser.objects.filter(pk=nouveau.pk).exists() is False