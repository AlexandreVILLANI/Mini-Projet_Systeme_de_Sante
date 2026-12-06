"""
comptes/urls.py : Déclaration des routes de l'application 'comptes'.
"""
from django.urls import path
from . import views

app_name = 'comptes'

urlpatterns = [
    path('inscription/', views.vue_inscription, name='inscription'),
    path('connexion/', views.vue_connexion, name='connexion'),
    path('deconnexion/', views.vue_deconnexion, name='deconnexion'),
    # Routes réservées à l'administrateur
    path('gestion/', views.vue_admin_liste_comptes, name='admin_liste_comptes'),
    path('gestion/ajouter/', views.vue_admin_ajouter_compte, name='admin_ajouter_compte'),
    path('gestion/<int:compte_id>/modifier/', views.vue_admin_modifier_compte, name='admin_modifier_compte'),
    path('gestion/<int:compte_id>/supprimer/', views.vue_admin_supprimer_compte, name='admin_supprimer_compte'),
]
