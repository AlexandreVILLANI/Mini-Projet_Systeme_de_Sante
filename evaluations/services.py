"""
evaluations/services.py : Service d'intégration du LLM (Ollama) et plan de secours.

Conforme au diagramme de classes UML :
- Classe 'ServiceIA_Ollama'
- Attributs :
    * modele : String = "qwen3:4b" (Qwen3-4B via Ollama)
    * urlApi : String = "http://localhost:11434/api/generate"
    * systemPrompt : String
- Méthodes :
    * analyserScore(score: int) -> String
    * genererPlan7Jours(score: int) -> String (ou PlanPedagogique)
- Exigences du cahier des charges :
    * Analyser le score WHO-5 et proposer un plan pédagogique de bien-être sur 7 jours.
    * Réponse de secours (fallback) si le LLM est indisponible.
    * Interdiction formelle des recommandations et diagnostics médicaux.

=== ÉTAT D'AVANCEMENT ===
[✅ FAIT] Classe ServiceIA_Ollama conforme au diagramme UML.
[✅ FAIT] Connexion réelle à l'API REST d'Ollama (http://localhost:11434/api/generate).
[✅ FAIT] Modèle qwen3:4b configuré avec désactivation du mode thinking ('think': False + nettoyage <think>).
[✅ FAIT] System prompt avec garde-fous éthiques stricts (aucun diagnostic médical autorisé).
[✅ FAIT] Filtre médical strict post-génération (bascule vers le plan de secours si diagnostic/prescription détecté).
[✅ FAIT] Méthode analyserScore() : interprétation pédagogique du score selon 3 niveaux.
[✅ FAIT] Méthode genererPlan7Jours() : appel HTTP avec timeout de 30s et bascule automatique sur fallback.
[✅ FAIT] Méthode extraire_jours() et formater_pour_affichage() pour un rendu propre côté interface.
[✅ FAIT] Méthode _plan_de_secours() : plan prédéfini si Ollama est hors ligne (Fallback).
[✅ FAIT] Tests unitaires (test_ia.py) : system_prompt, niveaux d'analyse, mocks Ollama, filtre médical, fallback.
"""
import re
import requests
from typing import Dict, List, Any, Optional


class ServiceIA_Ollama:
    """
    Connecteur vers le modèle de langage open source Qwen3-4B exécuté localement avec Ollama.
    """

    # Expressions régulières de filtrage strict post-génération :
    # empêchent toute recommandation médicamenteuse, posologie ou diagnostic clinique.
    MOTIFS_MEDICAUX_INTERDITS = [
        r"\bvous\s+(souffrez|êtes\s+atteint|avez\s+une?)\s+(de\s+|d')?(dépression|trouble|pathologie|maladie|burn[\s-]?out)",
        r"\b(dépression|dépressif|trouble\s+bipolaire|schizophrénie|anxiété\s+généralisée|trouble\s+obsessionnel)\b",
        r"\b(je\s+vous\s+diagnostique|mon\s+diagnostic|établi[rt]?\s+un\s+diagnostic|poser\s+un\s+diagnostic)\b",
        r"\b(prescri[re|ption|s]|ordonnance|antidépresseur|anxiolytique|somnifère|neuroleptique|bêta[\s-]?bloquant)\b",
        r"\b(prenez|prendre|posologie|dosage)\s+.*?\b(médicament|comprimé|gélule|mg|milligramme)\b",
        r"\b\d+\s*(mg|ml)\s*(par\s+jour|/jour|/j)\b",
        r"\btraitement\s+(médicamenteux|clinique|pharmacologique|thérapeutique)\b",
    ]

    # Formulations de mise en garde légitimes à ne pas bloquer par erreur
    MOTIFS_AUTORISES = [
        r"(aucun|pas\s+de|sans|jamais\s+de)\s+(diagnostic|traitement\s+médical|prescription)",
        r"ne\s+remplace\s+pas\s+un\s+(avis\s+)?médical",
    ]

    def __init__(
        self,
        modele: str = "qwen3:4b",
        url_api: str = "http://localhost:11434/api/generate"
    ):
        self.modele = modele
        self.urlApi = url_api
        
        # Garde-fou éthique et légal obligatoire (Cahier des charges)
        self.systemPrompt = (
            "Tu es un assistant éducatif bienveillant spécialisé dans le bien-être au quotidien pour l'application WellMind-Lab. "
            "RÈGLE ABSOLUE ET STRICTE : Tu n'es pas médecin. Tu ne dois JAMAIS poser de diagnostic médical, "
            "ni qualifier un état de maladie ou pathologie clinique (ex: dépression, anxiété clinique), "
            "ni prescrire de médicament ou de traitement médical. "
            "À partir du score WHO-5 fourni (sur 100), rédige une brève analyse pédagogique et un plan éducatif "
            "structuré sur exactement 7 jours (Jour 1 à Jour 7). "
            "Pour chaque jour, donne un conseil accessible, concret et positif (respiration, marche, sommeil, gratitude, lien social, créativité, bilan). "
            "Reste encourageant, concis et bienveillant."
        )

    def analyserScore(self, score_100: int) -> str:
        """
        Fournit une explication pédagogique du score obtenu sans diagnostic clinique.
        """
        if score_100 >= 70:
            return "Indice de bien-être élevé : bon équilibre général observé au cours des deux dernières semaines."
        elif score_100 >= 50:
            return "Indice de bien-être moyen : niveau satisfaisant avec des pistes d'amélioration pour prendre soin de vous."
        else:
            return "Indice de bien-être en vigilance : une période qui semble plus exigeante, invitant au repos et à l'écoute de soi."

    # Alias snake_case
    analyser_score = analyserScore

    def _nettoyer_reponse(self, texte: str) -> str:
        """
        Supprime les balises de réflexion interne (<think>...</think>) éventuellement
        émises par Qwen3 ainsi que les espaces superflus.
        """
        if not texte:
            return ""
        texte_propre = re.sub(r"<think>[\s\S]*?</think>", "", texte, flags=re.IGNORECASE)
        texte_propre = re.sub(r"</?think>", "", texte_propre, flags=re.IGNORECASE)
        return texte_propre.strip()

    def contient_contenu_medical_interdit(self, texte: str) -> bool:
        """
        Filtre strict de sécurité médicale.
        Vérifie si la réponse générée contient un diagnostic clinique, une mention
        de pathologie psychiatrique ou une prescription/posologie médicamenteuse.
        """
        if not texte:
            return False

        # Neutralise temporairement les phrases légitimes d'avertissement
        texte_filtre = texte.lower()
        for motif_ok in self.MOTIFS_AUTORISES:
            texte_filtre = re.sub(motif_ok, "", texte_filtre, flags=re.IGNORECASE)

        for motif in self.MOTIFS_MEDICAUX_INTERDITS:
            if re.search(motif, texte_filtre, flags=re.IGNORECASE):
                return True
        return False

    def _filtrer_reponse_medicale(self, texte: str, score_100: int) -> str:
        """
        Applique le filtre médical sur le texte du LLM.
        Si un contenu interdit est détecté, bascule immédiatement sur le plan de secours.
        """
        if not texte or self.contient_contenu_medical_interdit(texte):
            return self._plan_de_secours(score_100)
        return texte

    def genererPlan7Jours(self, score_100: int) -> str:
        """
        Interroge Ollama avec le modèle Qwen3-4B pour générer le plan sur 7 jours.
        Applique le nettoyage, le filtre médical strict, et bascule sur le plan
        de secours en cas d'erreur, d'indisponibilité ou de contenu non conforme.
        """
        analyse = self.analyserScore(score_100)
        user_prompt = (
            f"L'utilisateur a complété le questionnaire officiel WHO-5 de l'OMS.\n"
            f"Score calculé : {score_100} / 100.\n"
            f"Tendance : {analyse}\n\n"
            f"Explique brièvement ce score avec bienveillance (sans aucun diagnostic médical), "
            f"puis rédige le plan pédagogique de bien-être structuré sur 7 jours (Jour 1 à Jour 7) "
            f"avec pour chaque jour une action concrète et accessible."
        )

        payload = {
            "model": self.modele,
            "prompt": user_prompt,
            "system": self.systemPrompt,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0.6,
                "top_p": 0.9,
            }
        }

        try:
            # Appel HTTP vers le serveur Ollama local (mode thinking désactivé)
            response = requests.post(self.urlApi, json=payload, timeout=30)

            # Repli si une ancienne version d'Ollama n'accepte pas l'option 'think'
            if response.status_code == 400:
                payload_compat = {k: v for k, v in payload.items() if k != "think"}
                payload_compat["prompt"] = "/no_think\n" + user_prompt
                response = requests.post(self.urlApi, json=payload_compat, timeout=30)

            if response.status_code == 200:
                data = response.json()
                texte_genere = self._nettoyer_reponse(data.get("response", ""))
                if texte_genere:
                    return self._filtrer_reponse_medicale(texte_genere, score_100)

            # Si le code HTTP n'est pas 200 ou réponse vide, bascule sur la réponse de secours
            return self._plan_de_secours(score_100)

        except (requests.exceptions.RequestException, Exception):
            # Si Ollama est arrêté, timeout ou erreur réseau : plan de secours
            return self._plan_de_secours(score_100)

    # Alias snake_case
    generer_plan_7_jours = genererPlan7Jours

    def extraire_jours_structures(self, texte_plan: str) -> List[Dict[str, Any]]:
        """
        Extrait uniquement les jours explicitement structurés (Jour 1 à Jour 7)
        pour l'affichage visuel. Renvoie [] si le texte n'est pas découpé par jour.
        """
        texte_propre = self._nettoyer_reponse(texte_plan)
        pattern = r"(?:(?:###?\s*)?Jour\s*(\d)\s*[:\-–]?\s*([^\n\r]+)?)([\s\S]*?)(?=(?:###?\s*)?Jour\s*\d|\Z)"
        matches = list(re.finditer(pattern, texte_propre, re.IGNORECASE))

        if len(matches) < 5:
            return []

        jours = []
        for m in matches[:7]:
            num_jour = m.group(1)
            titre = (m.group(2) or "").strip().strip("*: -")
            contenu = m.group(3).strip()
            # Nettoyage Markdown basique sans altérer le sens
            titre = re.sub(r"\*\*(.*?)\*\*", r"\1", titre)
            contenu = re.sub(r"\*\*(.*?)\*\*", r"\1", contenu)
            contenu = re.sub(r"^\*+|\*+$", "", contenu).strip()
            if not titre:
                titre = f"Étape du jour {num_jour}"
            jours.append({
                "jour": int(num_jour),
                "titre": titre,
                "contenu": contenu or "Action de bien-être recommandée pour aujourd'hui."
            })
        return jours

    def formater_texte_affichage(self, texte_plan: str) -> str:
        """
        Prépare le texte du plan pour un affichage HTML propre en un bloc :
        supprime les balises <think> et les marqueurs Markdown bruts (#, **).
        """
        texte = self._nettoyer_reponse(texte_plan)
        texte = re.sub(r"^#{1,6}\s*", "", texte, flags=re.MULTILINE)
        texte = re.sub(r"\*\*(.*?)\*\*", r"\1", texte)
        return texte.strip()

    def extraire_jours(self, texte_plan: str) -> List[Dict[str, Any]]:
        """
        Extrait les 7 jours sous forme de liste structurée pour l'affichage visuel,
        ou renvoie un découpage propre par défaut.
        """
        jours_structures = self.extraire_jours_structures(texte_plan)
        if jours_structures:
            return jours_structures

        # Découpage par défaut si le texte est sous forme de liste ou de paragraphes
        texte_propre = self._nettoyer_reponse(texte_plan)
        lignes = [l.strip() for l in texte_propre.split("\n") if l.strip() and not l.startswith("#")]
        jours = []
        for idx in range(1, 8):
            contenu = lignes[idx - 1] if idx - 1 < len(lignes) else "Accordez-vous un moment de calme et de détente."
            jours.append({
                "jour": idx,
                "titre": f"Jour {idx}",
                "contenu": contenu
            })
        return jours

    def _plan_de_secours(self, score_100: int) -> str:
        """
        Plan pédagogique standard de secours (Fallback) exigé par le sujet du TP.
        Garantit qu'une réponse bienveillante est toujours fournie même sans Ollama.
        """
        analyse = self.analyserScore(score_100)
        return (
            f"### Plan Pédagogique de Bien-Être sur 7 Jours (Mode secours - LLM indisponible)\n\n"
            f"Analyse de l'indice : {analyse}\n\n"
            f"Jour 1 : Respiration & Pause — Consacrez 5 minutes à une respiration guidée ventrale pour relâcher les tensions musculaires.\n"
            f"Jour 2 : Activité physique douce — Faites une marche de 20 minutes en extérieur à un rythme confortable.\n"
            f"Jour 3 : Sommeil et déconnexion — Éteignez tous vos écrans 45 minutes avant de vous coucher pour favoriser l'endormissement.\n"
            f"Jour 4 : Gratitude & Positif — Notez sur un carnet trois moments agréables vécus au cours de votre journée.\n"
            f"Jour 5 : Lien social bienveillant — Partagez un échange chaleureux avec un proche ou un collègue.\n"
            f"Jour 6 : Pause ressourçante — Accordez-vous un temps dédié à une activité créative ou reposante (lecture, musique).\n"
            f"Jour 7 : Bilan hebdomadaire — Faites le point avec bienveillance sur votre semaine et identifiez ce qui vous a fait du bien."
        )
