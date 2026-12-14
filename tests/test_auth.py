"""
tests/test_auth.py : Tests Pytest pour l'authentification, les sessions et la sécurité.
"""
import pytest
from django.contrib.auth.hashers import identify_hasher
from django.urls import reverse

from comptes.models import CustomUser
from evaluations.models import Evaluation, PlanPedagogique


@pytest.mark.django_db
def test_mot_de_passe_hache_en_base(patient):
    """Le mot de passe n'est jamais stocké en clair et utilise PBKDF2-SHA256."""
    assert patient.password != 'WellMind#2026!'
    assert patient.password.startswith('pbkdf2_sha256$')
    assert identify_hasher(patient.password).algorithm == 'pbkdf2_sha256'
    assert patient.check_password('WellMind#2026!') is True
    assert patient.check_password('MauvaisMotDePasse!') is False


@pytest.mark.django_db
def test_inscription_publique_force_role_patient(client):
    """Une inscription publique force le rôle PATIENT même si ADMINISTRATEUR est injecté."""
    response = client.post(
        reverse('comptes:inscription'),
        {
            'username': 'nouveau_patient',
            'first_name': 'Lucas',
            'last_name': 'Bernard',
            'email': 'Lucas.Bernard@Exemple.fr',
            'password1': 'SuperSecret#2026',
            'password2': 'SuperSecret#2026',
            'role': CustomUser.Role.ADMINISTRATEUR,  # Tentative d'élévation de privilège
        },
    )
    assert response.status_code == 302
    assert response.url == reverse('comptes:connexion')

    user = CustomUser.objects.get(username='nouveau_patient')
    assert user.email == 'lucas.bernard@exemple.fr'
    assert user.role == CustomUser.Role.PATIENT
    assert user.is_staff is False
    assert user.password != 'SuperSecret#2026'


@pytest.mark.django_db
@pytest.mark.parametrize('identifiant', ['alice_patient', 'alice@wellmind.fr', 'ALICE@WELLMIND.FR'])
def test_connexion_par_username_ou_email(client, patient, identifiant):
    """L'utilisateur peut se connecter avec son identifiant ou son adresse email."""
    response = client.post(
        reverse('comptes:connexion'),
        {'username': identifiant, 'password': 'WellMind#2026!'},
    )
    assert response.status_code == 302
    assert response.url == reverse('evaluations:questionnaire')
    assert response.wsgi_request.user.is_authenticated is True


@pytest.mark.django_db
def test_connexion_refusee_compte_inactif_ou_mauvais_mdp(client, patient):
    """Un mauvais mot de passe ou un compte désactivé ne peut pas ouvrir de session."""
    resp_mdp = client.post(
        reverse('comptes:connexion'),
        {'username': patient.email, 'password': 'FauxPassword#99'},
    )
    assert resp_mdp.status_code == 200
    assert resp_mdp.wsgi_request.user.is_authenticated is False

    patient.is_active = False
    patient.save()

    resp_inactif = client.post(
        reverse('comptes:connexion'),
        {'username': patient.email, 'password': 'WellMind#2026!'},
    )
    assert resp_inactif.status_code == 200
    assert resp_inactif.wsgi_request.user.is_authenticated is False


@pytest.mark.django_db
def test_protection_open_redirect_connexion(client, patient):
    """Un paramètre ?next= vers un domaine externe est ignoré après connexion."""
    url = f"{reverse('comptes:connexion')}?next=https://site-malveillant.example"
    response = client.post(
        url,
        {'username': patient.email, 'password': 'WellMind#2026!'},
    )
    assert response.status_code == 302
    assert response.url == reverse('evaluations:questionnaire')


@pytest.mark.django_db
def test_deconnexion_detruit_la_session(client, patient):
    """Après déconnexion, la session est fermée et les pages protégées redirigent."""
    client.force_login(patient)
    resp_logout = client.post(reverse('comptes:deconnexion'))
    assert resp_logout.status_code == 302
    assert resp_logout.url == reverse('comptes:connexion')

    resp_protegee = client.get(reverse('evaluations:historique'))
    assert resp_protegee.status_code == 302
    assert reverse('comptes:connexion') in resp_protegee.url


@pytest.mark.django_db
@pytest.mark.parametrize(
    'nom_url',
    ['evaluations:questionnaire', 'evaluations:historique', 'comptes:admin_liste_comptes'],
)
def test_acces_anonyme_bloque_sur_pages_protegees(client, nom_url):
    """Un visiteur non connecté est redirigé vers la page de connexion."""
    response = client.get(reverse(nom_url))
    assert response.status_code == 302
    assert reverse('comptes:connexion') in response.url


@pytest.mark.django_db
def test_controle_acces_espace_admin(client, patient, admin_user):
    """Un Patient reçoit 403 sur l'espace admin ; un Administrateur y accède (200)."""
    url_gestion = reverse('comptes:admin_liste_comptes')

    client.force_login(patient)
    assert client.get(url_gestion).status_code == 403

    client.force_login(admin_user)
    assert client.get(url_gestion).status_code == 200

    # La suppression de compte n'est autorisée qu'en POST (405 en GET)
    url_supp = reverse('comptes:admin_supprimer_compte', args=[patient.pk])
    assert client.get(url_supp).status_code == 405
    assert CustomUser.objects.filter(pk=patient.pk).exists() is True


@pytest.mark.django_db
def test_isolation_donnees_sante_anti_idor_et_anti_cache(client, patient, autre_patient):
    """Un patient ne voit jamais les résultats ni l'historique d'un autre utilisateur."""
    eval_alice = Evaluation.objects.create(
        patient=patient,
        reponseQ1=4, reponseQ2=4, reponseQ3=3, reponseQ4=4, reponseQ5=5,
    )
    PlanPedagogique.objects.create(
        evaluation=eval_alice,
        contenuTexte="Plan confidentiel d'Alice",
    )
    eval_bob = Evaluation.objects.create(
        patient=autre_patient,
        reponseQ1=1, reponseQ2=2, reponseQ3=1, reponseQ4=2, reponseQ5=1,
    )

    # Bob tente d'accéder directement aux résultats d'Alice par son ID -> 404
    client.force_login(autre_patient)
    resp_idor = client.get(reverse('evaluations:resultats', args=[eval_alice.id]))
    assert resp_idor.status_code == 404

    # L'historique de Bob ne contient que son évaluation
    resp_hist = client.get(reverse('evaluations:historique'))
    assert resp_hist.status_code == 200
    assert list(resp_hist.context['evaluations']) == [eval_bob]
    assert 'no-store' in resp_hist.headers.get('Cache-Control', '')

    # Alice accède bien à ses propres résultats
    client.force_login(patient)
    resp_ok = client.get(reverse('evaluations:resultats', args=[eval_alice.id]))
    assert resp_ok.status_code == 200
    assert 'no-store' in resp_ok.headers.get('Cache-Control', '')