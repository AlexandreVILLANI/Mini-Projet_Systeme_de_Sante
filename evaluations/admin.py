"""
evaluations/admin.py : Configuration de l'interface d'administration Django pour les évaluations et plans pédagogiques.
"""
from django.contrib import admin
from .models import Evaluation, PlanPedagogique


@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'scoreBrut', 'scoreSur100', 'dateEvaluation')
    list_filter = ('dateEvaluation',)
    ordering = ('-dateEvaluation',)
    search_fields = ('patient__username',)


@admin.register(PlanPedagogique)
class PlanPedagogiqueAdmin(admin.ModelAdmin):
    list_display = ('id', 'evaluation', 'dateGeneration')
    ordering = ('-dateGeneration',)

