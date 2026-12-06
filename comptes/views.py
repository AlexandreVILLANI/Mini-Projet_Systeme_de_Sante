"""
comptes/views.py : Contrôleurs pour l'inscription, la connexion et la déconnexion.

Sécurité mise en œuvre :
- Mots de passe hachés à l'enregistrement (PBKDF2/SHA256).
- Gestion des sessions utilisateur authentifiées.
- Validation stricte des formulaires côté serveur.
- Protection contre les attaques CSRF.

=== ÉTAT D'AVANCEMENT ===
[✅ FAIT] vue_inscription : formulaire InscriptionForm validé, hachage du mot de passe, enregistrement
          en base de données, redirection vers la connexion avec message de succès.
[✅ FAIT] vue_connexion : AuthenticationForm, login() Django (session), redirection vers ?next=.
[✅ FAIT] vue_deconnexion : logout() Django, destruction de la session.
[✅ FAIT] Si déjà connecté, l'utilisateur est redirigé directement vers le questionnaire.

[❌ RESTE À FAIRE] Pas de vue d'administration : liste des comptes, modification, suppression
          (côté Administrateur, méthodes listerComptes, ajouterCompte, modifierCompte,
          supprimerCompte du diagramme UML).
[❌ RESTE À FAIRE] Pas de gestion du rôle Administrateur dans la navigation (accès différencié).
"""

from functools import wraps
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    AdminCreationCompteForm,
    AdminModificationCompteForm,
    ConnexionForm,
    InscriptionForm,
)
from .models import Administrateur, CustomUser

def admin_required(view_func):
    """Restreint l'accès aux utilisateurs authentifiés ayant le rôle Administrateur."""
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.est_admin():
            return HttpResponseForbidden("Accès refusé : espace réservé aux administrateurs.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def vue_inscription(request):
    """
    Traitement sécurisé de l'inscription d'un nouvel utilisateur.
    """
    if request.user.is_authenticated:
        return redirect('evaluations:questionnaire')

    if request.method == 'POST':
        form = InscriptionForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(
                request, 
                f"Compte {user.username} créé avec succès ! Connectez-vous pour commencer votre évaluation."
            )
            return redirect('comptes:connexion')
        else:
            messages.error(request, "Erreur dans le formulaire. Veuillez vérifier vos informations.")
    else:
        form = InscriptionForm()

    return render(request, 'comptes/inscription.html', {'form': form})


def vue_connexion(request):
    """
    Authentification sécurisée et ouverture de session utilisateur.
    """
    if request.user.is_authenticated:
        return redirect('evaluations:questionnaire')

    if request.method == 'POST':
        form = ConnexionForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Connexion réussie ! Bienvenue {user.first_name or user.username}.")
            
            # Redirection vers la page demandée ou vers le questionnaire par défaut
            prochaine_page = request.POST.get('next') or request.GET.get('next')
            if prochaine_page and url_has_allowed_host_and_scheme(
                url=prochaine_page,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(prochaine_page)
            return redirect('evaluations:questionnaire')
        else:
            messages.error(request, "Identifiant ou mot de passe incorrect.")
    else:
        form = ConnexionForm()

    return render(request, 'comptes/connexion.html', {'form': form})


def vue_deconnexion(request):
    """
    Fermeture sécurisée de la session utilisateur.
    """
    CustomUser.seDeconnecter(request)
    messages.info(request, "Vous avez été déconnecté avec succès.")
    return redirect('comptes:connexion')

#GESTION DES COMPTES (RÔLE ADMINISTRATEUR )

@admin_required
def vue_admin_liste_comptes(request):
    """Affiche la liste de tous les comptes (Administrateur.listerComptes)."""
    admin_user = Administrateur.objects.get(pk=request.user.pk)
    comptes = admin_user.listerComptes()
    return render(request, 'comptes/admin_comptes.html', {'comptes': comptes})


@admin_required
def vue_admin_ajouter_compte(request):
    """Crée un nouveau compte via Administrateur.ajouterCompte."""
    admin_user = Administrateur.objects.get(pk=request.user.pk)

    if request.method == 'POST':
        form = AdminCreationCompteForm(request.POST)
        if form.is_valid():
            nouveau_compte = form.save(commit=False)
            admin_user.ajouterCompte(nouveau_compte)
            messages.success(request, f"Compte '{nouveau_compte.username}' créé avec succès.")
            return redirect('comptes:admin_liste_comptes')
        messages.error(request, "Impossible de créer le compte. Vérifiez les champs.")
    else:
        form = AdminCreationCompteForm()

    return render(request, 'comptes/admin_compte_form.html', {
        'form': form,
        'action': 'Ajouter un compte',
    })


@admin_required
def vue_admin_modifier_compte(request, compte_id):
    """Modifie un compte existant via Administrateur.modifierCompte."""
    admin_user = Administrateur.objects.get(pk=request.user.pk)
    compte = get_object_or_404(CustomUser, pk=compte_id)

    if request.method == 'POST':
        form = AdminModificationCompteForm(request.POST, instance=compte)
        if form.is_valid():
            compte_modifie = form.save(commit=False)
            admin_user.modifierCompte(compte_modifie)
            messages.success(request, f"Compte '{compte_modifie.username}' mis à jour.")
            return redirect('comptes:admin_liste_comptes')
        messages.error(request, "Impossible de modifier le compte. Vérifiez les champs.")
    else:
        form = AdminModificationCompteForm(instance=compte)

    return render(request, 'comptes/admin_compte_form.html', {
        'form': form,
        'action': f"Modifier {compte.username}",
        'compte': compte,
    })


@admin_required
@require_POST
def vue_admin_supprimer_compte(request, compte_id):
    """Supprime un compte via Administrateur.supprimerCompte (requête POST uniquement)."""
    admin_user = Administrateur.objects.get(pk=request.user.pk)
    try:
        admin_user.supprimerCompte(compte_id)
        messages.success(request, "Le compte a été supprimé avec succès.")
    except ValueError as err:
        messages.error(request, str(err))
    except CustomUser.DoesNotExist:
        messages.error(request, "Compte introuvable.")
    return redirect('comptes:admin_liste_comptes')