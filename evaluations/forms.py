"""
evaluations/forms.py : Formulaire pour le questionnaire officiel OMS WHO-5.

Validation stricte côté serveur :
- 5 champs obligatoires (q1 à q5) avec widget RadioSelect.
- Échelle de Likert officielle (0 à 5) uniquement.
- Rejet de toute valeur manquante, non entière ou hors bornes [0, 5].
"""
from django import forms

CHOIX_LIKERT = [
    (5, "Tout le temps"),
    (4, "La plupart du temps"),
    (3, "Plus de la moitié du temps"),
    (2, "Moins de la moitié du temps"),
    (1, "De temps en temps"),
    (0, "À aucun moment"),
]


class QuestionnaireWHO5Form(forms.Form):
    """Formulaire WHO-5 garantissant 5 réponses entières obligatoires entre 0 et 5."""

    q1 = forms.TypedChoiceField(
        label="Je me suis senti(e) gai(e) et de bonne humeur",
        choices=CHOIX_LIKERT,
        coerce=int,
        required=True,
        widget=forms.RadioSelect,
        error_messages={
            'required': "Veuillez répondre à la question 1.",
            'invalid_choice': "La réponse à la question 1 doit être un entier entre 0 et 5.",
        },
    )
    q2 = forms.TypedChoiceField(
        label="Je me suis senti(e) calme et détendu(e)",
        choices=CHOIX_LIKERT,
        coerce=int,
        required=True,
        widget=forms.RadioSelect,
        error_messages={
            'required': "Veuillez répondre à la question 2.",
            'invalid_choice': "La réponse à la question 2 doit être un entier entre 0 et 5.",
        },
    )
    q3 = forms.TypedChoiceField(
        label="Je me suis senti(e) actif/ve et vigoureux/se",
        choices=CHOIX_LIKERT,
        coerce=int,
        required=True,
        widget=forms.RadioSelect,
        error_messages={
            'required': "Veuillez répondre à la question 3.",
            'invalid_choice': "La réponse à la question 3 doit être un entier entre 0 et 5.",
        },
    )
    q4 = forms.TypedChoiceField(
        label="Je me suis réveillé(e) frais/fraîche et dispos(e)",
        choices=CHOIX_LIKERT,
        coerce=int,
        required=True,
        widget=forms.RadioSelect,
        error_messages={
            'required': "Veuillez répondre à la question 4.",
            'invalid_choice': "La réponse à la question 4 doit être un entier entre 0 et 5.",
        },
    )
    q5 = forms.TypedChoiceField(
        label="Ma vie quotidienne a été remplie de choses qui m'intéressent",
        choices=CHOIX_LIKERT,
        coerce=int,
        required=True,
        widget=forms.RadioSelect,
        error_messages={
            'required': "Veuillez répondre à la question 5.",
            'invalid_choice': "La réponse à la question 5 doit être un entier entre 0 et 5.",
        },
    )

