"""
comptes/models.py : Modélisation des comptes utilisateurs.

Conforme au diagramme UML :
- Classe Compte (ici CustomUser héritant d'AbstractUser)
- Attributs : nom, email, motDePasse, dateCreation, role
- Rôles : PATIENT, ADMINISTRATEUR

=== ÉTAT D'AVANCEMENT ===
[✅ FAIT] Classe CustomUser définie avec les champs nom, email, role (PATIENT / ADMINISTRATEUR)
[✅ FAIT] Héritage de AbstractUser (gestion des mots de passe, sessions, permissions)
[✅ FAIT] Méthodes est_patient() et est_admin()
[✅ FAIT] Migration de la base de données générée et appliquée (comptes/migrations/0001_initial.py)
[✅ FAIT] Déclaré comme AUTH_USER_MODEL dans settings.py

[❌ RESTE À FAIRE] Pas de vue de profil utilisateur (édition du nom, email, mot de passe)
[❌ RESTE À FAIRE] Pas de réinitialisation de mot de passe
[❌ RESTE À FAIRE] Pas de gestion des comptes Administrateur côté interface (CRUD)
"""

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import identify_hasher
from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        PATIENT = 'PATIENT', 'Patient'
        ADMINISTRATEUR = 'ADMINISTRATEUR', 'Administrateur'

    email = models.EmailField(
        unique=True,
        verbose_name="Adresse email",
        help_text="Adresse email unique associée au compte."
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PATIENT,
        verbose_name="Rôle",
        help_text="Définit si l'utilisateur est un patient ou un administrateur."
    )

    def clean(self):
        """Normalise l'email avant les vérifications d'unicité."""
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()
    
    def save(self, *args, **kwargs):
        """Normalise l'email et synchronise le rôle avec les droits d'accès admin."""
        if self.email:
            self.email = self.email.strip().lower()

        if self.is_superuser:
            self.role = self.Role.ADMINISTRATEUR
            self.is_staff = True
        elif self.role == self.Role.ADMINISTRATEUR:
            self.is_staff = True
        else:
            self.is_staff = False

        super().save(*args, **kwargs)

    @classmethod
    def seConnecter(cls, request, identifiant: str, mot_de_passe: str) -> bool:
        """
        Authentifie un compte par username ou email et ouvre la session Django.
        Conforme à Compte.seConnecter() : boolean.
        """
        username = (identifiant or "").strip()
        if '@' in username:
            utilisateur = cls.objects.filter(email__iexact=username).first()
            if utilisateur:
                username = utilisateur.username

        user = authenticate(request, username=username, password=mot_de_passe)
        if user is not None and user.is_active:
            login(request, user)
            return True
        return False

    @staticmethod
    def seDeconnecter(request) -> None:
        """
        Ferme la session courante.
        Conforme à Compte.seDeconnecter() : void.
        """
        logout(request)
    
    def est_patient(self):
        """Vérifie si le compte est un patient."""
        return self.role == self.Role.PATIENT

    def est_admin(self):
        """Vérifie si le compte est un administrateur."""
        return self.role == self.Role.ADMINISTRATEUR or self.is_staff or self.is_superuser

    def __str__(self):
        nom_affiche = self.get_full_name() or self.username
        return f"{nom_affiche} ({self.get_role_display()})"

class Administrateur(CustomUser):
    """
    Sous-classe métier Administrateur (modèle proxy héritant de CustomUser).
    Centralise la gestion des comptes conformément au diagramme UML.
    """
    class Meta:
        proxy = True
        verbose_name = "Administrateur"
        verbose_name_plural = "Administrateurs"

    def _verifier_droits_admin(self) -> None:
        if not self.est_admin():
            raise PermissionError("Action réservée aux administrateurs.")

    def listerComptes(self):
        """Retourne l'ensemble des comptes utilisateurs."""
        self._verifier_droits_admin()
        return CustomUser.objects.all().order_by('-date_joined')

    def ajouterCompte(self, c: CustomUser, mot_de_passe: str = None) -> CustomUser:
        """Ajoute un compte en garantissant que le mot de passe est toujours haché."""
        self._verifier_droits_admin()
        if mot_de_passe:
            c.set_password(mot_de_passe)
        elif c.password:
            try:
                identify_hasher(c.password)
            except ValueError:
                c.set_password(c.password)
        c.full_clean()
        c.save()
        return c

    def modifierCompte(self, c: CustomUser) -> CustomUser:
        """Enregistre les modifications d'un compte existant."""
        self._verifier_droits_admin()
        if not c.pk:
            raise ValueError("Le compte à modifier doit déjà exister en base.")
        c.full_clean()
        c.save()
        return c

    def supprimerCompte(self, compte_id: int) -> None:
        """Supprime un compte par son identifiant (interdit l'auto-suppression)."""
        self._verifier_droits_admin()
        if self.pk == compte_id:
            raise ValueError("Un administrateur ne peut pas supprimer son propre compte.")
        compte = CustomUser.objects.get(pk=compte_id)
        compte.delete()

class Patient(CustomUser):
    """
    Sous-classe métier Patient (modèle proxy héritant de CustomUser).
    Implémente les opérations métier du patient définies dans le diagramme UML.
    """
    class Meta:
        proxy = True
        verbose_name = "Patient"
        verbose_name_plural = "Patients"

    def repondreQuestionnaire(self, q1: int, q2: int, q3: int, q4: int, q5: int):
        """Crée et enregistre une nouvelle évaluation WHO-5 pour ce patient."""
        from evaluations.models import Evaluation
        return Evaluation.objects.create(
            patient=self,
            reponseQ1=q1,
            reponseQ2=q2,
            reponseQ3=q3,
            reponseQ4=q4,
            reponseQ5=q5,
        )

    def consulterHistorique(self):
        """Retourne les évaluations du patient triées de la plus récente à la plus ancienne."""
        return self.evaluations.all().order_by('-dateEvaluation')

    def consulterPlan(self, evaluation_id: int):
        """Retourne le plan pédagogique associé à une évaluation appartenant à ce patient."""
        from evaluations.models import PlanPedagogique
        return PlanPedagogique.objects.get(
            evaluation_id=evaluation_id,
            evaluation__patient=self,
        )