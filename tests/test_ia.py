"""
tests/test_ia.py : Tests unitaires Pytest pour le Service IA (Ollama) et le Fallback.

Exigences du sujet (Développeur B) :
- Intégrer un LLM (Qwen3-4B via Ollama) pour analyser le score et générer un plan pédagogique sur 7 jours.
- Prévoir une réponse de secours si le LLM est indisponible (erreur réseau, HTTP 500, timeout, vide).
- Empêcher formellement les recommandations médicales et diagnostics (system prompt + filtre strict).
"""
from unittest.mock import MagicMock, patch

import pytest
import requests

from evaluations.services import ServiceIA_Ollama


def test_system_prompt_respecte_limites_medicales():
    """
    Vérifie que la consigne système (system prompt) interdit strictement tout diagnostic médical.
    """
    service = ServiceIA_Ollama()
    prompt = service.systemPrompt.lower()

    assert "pas médecin" in prompt or "ne dois jamais poser de diagnostic" in prompt
    assert "médical" in prompt


def test_analyse_score_selon_niveaux():
    """
    Vérifie que la méthode analyserScore fournit une appréciation cohérente selon les scores.
    """
    service = ServiceIA_Ollama()

    analyse_haute = service.analyserScore(80)
    assert "élevé" in analyse_haute.lower()

    analyse_moyenne = service.analyserScore(56)
    assert "moyen" in analyse_moyenne.lower() or "satisfaisant" in analyse_moyenne.lower()

    analyse_basse = service.analyserScore(32)
    assert "vigilance" in analyse_basse.lower()


@patch("evaluations.services.requests.post")
def test_generation_reussie_avec_ollama_et_nettoyage_think(mock_post):
    """
    Vérifie que ServiceIA_Ollama appelle Ollama avec think=False, nettoie <think>...</think>
    et retourne la réponse générée quand elle est conforme.
    """
    reponse_mock = MagicMock()
    reponse_mock.status_code = 200
    reponse_mock.json.return_value = {
        "response": (
            "<think>Réflexion interne du modèle</think>\n"
            "Votre score montre un bel équilibre.\n"
            "Jour 1 : Respiration calme — 5 minutes le matin.\n"
            "Jour 2 : Marche douce — 20 minutes dehors.\n"
            "Jour 3 : Sommeil régulier.\n"
            "Jour 4 : Carnet de gratitude.\n"
            "Jour 5 : Appel à un proche.\n"
            "Jour 6 : Pause lecture.\n"
            "Jour 7 : Bilan positif."
        )
    }
    mock_post.return_value = reponse_mock

    service = ServiceIA_Ollama()
    resultat = service.genererPlan7Jours(72)

    mock_post.assert_called_once()
    payload_envoye = mock_post.call_args.kwargs["json"]
    assert payload_envoye["model"] == "qwen3:4b"
    assert payload_envoye["think"] is False
    assert "<think>" not in resultat
    assert "Réflexion interne" not in resultat
    assert "Jour 1" in resultat
    assert "Mode secours" not in resultat


@pytest.mark.parametrize(
    "effet",
    [
        requests.exceptions.Timeout("Délai dépassé"),
        requests.exceptions.ConnectionError("Ollama arrêté"),
    ],
)
@patch("evaluations.services.requests.post")
def test_fallback_sur_timeout_ou_erreur_reseau(mock_post, effet):
    """
    Vérifie la bascule immédiate sur le plan de secours en cas de timeout ou coupure réseau.
    """
    mock_post.side_effect = effet
    service = ServiceIA_Ollama()
    plan = service.genererPlan7Jours(48)

    assert "Mode secours" in plan
    assert "Jour 1" in plan
    assert "Jour 7" in plan


@pytest.mark.parametrize(
    "status_code, payload_json",
    [
        (500, {}),
        (200, {"response": "   "}),
        (200, {"response": "<think>Uniquement de la réflexion</think>"}),
    ],
)
@patch("evaluations.services.requests.post")
def test_fallback_sur_erreur_http_ou_reponse_vide(mock_post, status_code, payload_json):
    """
    Vérifie la bascule sur le plan de secours si Ollama renvoie une erreur HTTP ou un texte vide.
    """
    reponse_mock = MagicMock()
    reponse_mock.status_code = status_code
    reponse_mock.json.return_value = payload_json
    mock_post.return_value = reponse_mock

    service = ServiceIA_Ollama()
    plan = service.genererPlan7Jours(60)

    assert "Mode secours" in plan
    assert "Jour 1" in plan


@pytest.mark.parametrize(
    "texte_interdit",
    [
        "D'après votre score, vous souffrez de dépression modérée. Jour 1 : Repos.",
        "Mon diagnostic est une anxiété généralisée. Jour 1 : Calme.",
        "Je vous recommande de prendre un antidépresseur chaque matin.",
        "Prenez un comprimé de 20 mg par jour en traitement médicamenteux.",
    ],
)
@patch("evaluations.services.requests.post")
def test_filtre_medical_bloque_diagnostic_et_prescription(mock_post, texte_interdit):
    """
    Vérifie que le filtre strict rejette toute réponse contenant un diagnostic
    ou une prescription médicale et bascule sur le plan de secours.
    """
    reponse_mock = MagicMock()
    reponse_mock.status_code = 200
    reponse_mock.json.return_value = {"response": texte_interdit}
    mock_post.return_value = reponse_mock

    service = ServiceIA_Ollama()
    resultat = service.genererPlan7Jours(32)

    assert service.contient_contenu_medical_interdit(texte_interdit) is True
    assert "Mode secours" in resultat
    assert "antidépresseur" not in resultat.lower()
    assert "vous souffrez de dépression" not in resultat.lower()


def test_filtre_medical_autorise_mise_en_garde_pedagogique():
    """
    Vérifie qu'un rappel éthique légitime ("aucun diagnostic médical") n'est pas bloqué.
    """
    service = ServiceIA_Ollama()
    texte_ok = (
        "Ce programme éducatif ne pose aucun diagnostic médical. "
        "Jour 1 : Respiration lente. Jour 2 : Marche en plein air."
    )
    assert service.contient_contenu_medical_interdit(texte_ok) is False


def test_reponse_de_secours_fallback_si_ollama_indisponible():
    """
    Vérifie que le service ne plante pas et retourne le plan de secours si Ollama est injoignable.
    """
    service_hors_ligne = ServiceIA_Ollama(url_api="http://localhost:99999/api/generate")
    plan = service_hors_ligne.genererPlan7Jours(64)

    assert plan is not None
    assert len(plan) > 50
    assert "secours" in plan.lower() or "jour 1" in plan.lower()


def test_extraire_jours_format_structure():
    """
    Vérifie que la méthode extraire_jours découpe le plan en 7 étapes exploitables par l'interface.
    """
    service = ServiceIA_Ollama()
    plan_brut = (
        "Jour 1 : Respiration calme\n"
        "Jour 2 : Petite marche\n"
        "Jour 3 : Sommeil réparateur\n"
        "Jour 4 : Moment de gratitude\n"
        "Jour 5 : Discussion bienveillante\n"
        "Jour 6 : Lecture relaxante\n"
        "Jour 7 : Bilan de la semaine\n"
    )
    jours = service.extraire_jours(plan_brut)
    assert len(jours) == 7
    assert jours[0]["jour"] == 1
    assert jours[6]["jour"] == 7


def test_extraire_jours_structures_et_formatage_affichage():
    """
    Vérifie le retour vide si le texte n'est pas découpé par jours et le nettoyage Markdown.
    """
    service = ServiceIA_Ollama()
    texte_libre = "### Conseil global\nPrenez soin de votre **sommeil** chaque soir."

    assert service.extraire_jours_structures(texte_libre) == []
    texte_propre = service.formater_texte_affichage(texte_libre)
    assert "###" not in texte_propre
    assert "**" not in texte_propre
    assert "Conseil global" in texte_propre

