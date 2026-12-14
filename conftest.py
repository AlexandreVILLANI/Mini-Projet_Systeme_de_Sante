"""
conftest.py : Fixtures Pytest globales pour le backend WellMind-Lab.
"""
import pytest
from comptes.models import CustomUser


@pytest.fixture(autouse=True)
def autoriser_testserver(settings):
    """Autorise l'hôte interne 'testserver' utilisé par le client de test Django."""
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, 'testserver']


@pytest.fixture
def patient(db):
    """Crée un compte Patient standard pour les tests."""
    return CustomUser.objects.create_user(
        username='alice_patient',
        email='alice@wellmind.fr',
        first_name='Alice',
        last_name='Martin',
        password='WellMind#2026!',
        role=CustomUser.Role.PATIENT,
    )


@pytest.fixture
def autre_patient(db):
    """Crée un second Patient pour tester l'isolation des données."""
    return CustomUser.objects.create_user(
        username='bob_patient',
        email='bob@wellmind.fr',
        first_name='Bob',
        last_name='Durand',
        password='WellMind#2026!',
        role=CustomUser.Role.PATIENT,
    )


@pytest.fixture
def admin_user(db):
    """Crée un compte Administrateur pour tester les droits et le CRUD."""
    return CustomUser.objects.create_user(
        username='admin_wellmind',
        email='admin@wellmind.fr',
        first_name='Claire',
        last_name='Admin',
        password='AdminSecure#2026!',
        role=CustomUser.Role.ADMINISTRATEUR,
    )