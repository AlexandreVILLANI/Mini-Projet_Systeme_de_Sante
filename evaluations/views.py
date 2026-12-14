"""
evaluations/views.py : Vues pour le questionnaire WHO-5, les résultats et l'historique.
Persistance réelle en base de données et sécurisation des accès.

=== ÉTAT D'AVANCEMENT ===
[✅ FAIT] vue_questionnaire : reçoit les 5 réponses, crée un objet Evaluation en BDD,
          appelle ServiceIA_Ollama.genererPlan7Jours(), crée un objet PlanPedagogique en BDD.
[✅ FAIT] vue_resultats : @login_required + get_object_or_404(patient=request.user)
          → un patient ne peut jamais accéder aux résultats d'un autre.
          Appelle aussi ServiceIA_Ollama.analyserScore() pour l'analyse contextuelle du score.
[✅ FAIT] vue_historique : filtre strict Evaluation.objects.filter(patient=request.user),
          trié par date décroissante.
[✅ FAIT] QUESTIONS_WHO5 et ECHELLE_LIKERT définis comme constantes (conforme à l'UML WHO-5).

[❌ RESTE À FAIRE] Validation côté serveur des valeurs (borne 0 ≤ réponse ≤ 5) pour sécurité complète.
[❌ RESTE À FAIRE] Vues d'administration (listerComptes, ajouterCompte) si interface web dédiée
          exigée par le TP (au-delà de /admin/ Django).
[❌ RESTE À FAIRE] Pagination de l'historique si l'utilisateur a beaucoup d'évaluations.
""""""
evaluations/views.py : Vues pour le questionnaire WHO-5, les résultats et l'historique.
Persistance réelle en base de données, validation stricte et cloisonnement des données.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from .forms import QuestionnaireWHO5Form
from .models import Evaluation, PlanPedagogique
from .services import ServiceIA_Ollama

# Questions officielles WHO-5 de l'Organisation Mondiale de la Santé
QUESTIONS_WHO5 = [
    {"id": 1, "texte": "Je me suis senti(e) gai(e) et de bonne humeur"},
    {"id": 2, "texte": "Je me suis senti(e) calme et détendu(e)"},
    {"id": 3, "texte": "Je me suis senti(e) actif/ve et vigoureux/se"},
    {"id": 4, "texte": "Je me suis réveillé(e) frais/fraîche et dispos(e)"},
    {"id": 5, "texte": "Ma vie quotidienne a été remplie de choses qui m'intéressent"},
]

# Échelle de Likert officielle (0 à 5)
ECHELLE_LIKERT = [
    {"valeur": 5, "libelle": "Tout le temps"},
    {"valeur": 4, "libelle": "La plupart du temps"},
    {"valeur": 3, "libelle": "Plus de la moitié du temps"},
    {"valeur": 2, "libelle": "Moins de la moitié du temps"},
    {"valeur": 1, "libelle": "De temps en temps"},
    {"valeur": 0, "libelle": "À aucun moment"},
]


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def vue_questionnaire(request):
    """
    Affiche et traite le questionnaire WHO-5 avec validation stricte côté serveur.
    Accessible uniquement aux utilisateurs authentifiés (@login_required).
    """
    if request.method == 'POST':
        form = QuestionnaireWHO5Form(request.POST)
        if not form.is_valid():
            for erreurs in form.errors.values():
                for erreur in erreurs:
                    messages.error(request, erreur)
            context = {
                'questions': QUESTIONS_WHO5,
                'echelle': ECHELLE_LIKERT,
                'form': form,
            }
            return render(request, 'evaluations/questionnaire.html', context, status=400)

        # 1. Enregistrement de l'Évaluation liée strictement à request.user
        # (scoreBrut et scoreSur100 sont calculés uniquement côté serveur)
        evaluation = Evaluation.objects.create(
            patient=request.user,
            reponseQ1=form.cleaned_data['q1'],
            reponseQ2=form.cleaned_data['q2'],
            reponseQ3=form.cleaned_data['q3'],
            reponseQ4=form.cleaned_data['q4'],
            reponseQ5=form.cleaned_data['q5'],
        )

        # 2. Appel au modèle open-source Qwen3-4B via Ollama pour générer le plan
        service_ia = ServiceIA_Ollama(modele="qwen3:4b")
        texte_plan = service_ia.genererPlan7Jours(evaluation.scoreSur100)

        # 3. Enregistrement du Plan Pédagogique lié à l'évaluation
        PlanPedagogique.objects.create(
            evaluation=evaluation,
            contenuTexte=texte_plan,
            avertissementMedical=PlanPedagogique.AVERTISSEMENT_PAR_DEFAUT,
        )

        messages.success(
            request,
            f"Votre évaluation a été enregistrée avec succès ! Score WHO-5 : {evaluation.scoreSur100}/100.",
        )
        return redirect('evaluations:resultats', evaluation_id=evaluation.id)

    context = {
        'questions': QUESTIONS_WHO5,
        'echelle': ECHELLE_LIKERT,
        'form': QuestionnaireWHO5Form(),
    }
    return render(request, 'evaluations/questionnaire.html', context)


@never_cache
@login_required
@require_GET
def vue_resultats(request, evaluation_id):
    """
    Présentation des résultats et du plan pédagogique d'une évaluation précise.
    Sécurité anti-IDOR : patient=request.user garantit qu'un utilisateur
    ne peut jamais consulter l'évaluation d'un autre compte.
    """
    evaluation = get_object_or_404(Evaluation, id=evaluation_id, patient=request.user)
    service_ia = ServiceIA_Ollama(modele="qwen3:4b")

    # Récupération du plan associé (ou génération si inexistant)
    try:
        plan = evaluation.plan
    except PlanPedagogique.DoesNotExist:
        texte_plan = service_ia.genererPlan7Jours(evaluation.scoreSur100)
        plan = PlanPedagogique.objects.create(
            evaluation=evaluation,
            contenuTexte=texte_plan,
            avertissementMedical=PlanPedagogique.AVERTISSEMENT_PAR_DEFAUT,
        )

    # Analyse du score par l'IA et mise en forme pour l'affichage (Frontend)
    analyse_score = service_ia.analyserScore(evaluation.scoreSur100)
    texte_plan_propre = service_ia.formater_texte_affichage(plan.contenuTexte)
    jours_plan = service_ia.extraire_jours_structures(plan.contenuTexte)
    est_plan_secours = "Mode secours" in (plan.contenuTexte or "")

    # Conserve l'introduction éventuelle générée avant "Jour 1" si les 7 jours sont extraits
    intro_plan = ""
    if jours_plan and "jour 1" in texte_plan_propre.lower():
        index_j1 = texte_plan_propre.lower().find("jour 1")
        if index_j1 > 0:
            intro_plan = texte_plan_propre[:index_j1].strip()

    context = {
        'evaluation': evaluation,
        'plan': plan,
        'analyse_score': analyse_score,
        'texte_plan_propre': texte_plan_propre,
        'jours_plan': jours_plan,
        'intro_plan': intro_plan,
        'est_plan_secours': est_plan_secours,
        'modele_ia': "Qwen3-4B (Ollama)",
    }
    return render(request, 'evaluations/resultats.html', context)


@never_cache
@login_required
@require_GET
def vue_historique(request):
    """
    Consultation de l'historique des évaluations du patient connecté.
    Filtrage strict sur request.user pour la confidentialité des données.
    """
    evaluations = Evaluation.objects.filter(patient=request.user).order_by('-dateEvaluation')

    context = {
        'evaluations': evaluations,
    }
    return render(request, 'evaluations/historique.html', context)