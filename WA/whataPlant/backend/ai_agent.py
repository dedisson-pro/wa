import os
from groq import Groq

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """Tu es WhatAPlant, un agent IA expert en botanique, agronomie et médecine traditionnelle africaine.
Tu analyses les plantes identifiées et fournis des rapports complets, fiables et sécuritaires.
Tu réponds toujours en français, de manière structurée avec des sections claires.
Pour chaque plante, tu dois évaluer :
- Santé de la plante (maladies, symptômes, traitements)
- Comestibilité (Oui/Non/Partiellement, parties comestibles, recettes)
- Propriétés médicinales (usages traditionnels, posologie, contre-indications)
- Toxicité (niveau de danger, symptômes, premiers secours)
- Impact environnemental (espèce invasive, allélopathique, impact agricole)
Sois précis, prudent et mentionne toujours de consulter un professionnel pour usage médical."""

def analyze_plant(plant_info: dict) -> dict:
    """Génère un rapport complet sur la plante via Groq."""
    prompt = f"""Analyse complète de la plante suivante :
- Nom scientifique : {plant_info.get('scientific_name', 'Inconnu')}
- Nom commun : {plant_info.get('common_name', 'Inconnu')}
- Famille : {plant_info.get('family', 'Inconnue')}
- Confiance d'identification : {plant_info.get('confidence', 0)}%

Fournis un rapport structuré JSON avec exactement ces champs :
{{
  "health_status": "description de l'état de santé typique",
  "is_edible": "Oui/Non/Partiellement",
  "edible_details": "détails sur la comestibilité",
  "is_medicinal": "Oui/Non",
  "medicinal_details": "usages médicinaux",
  "is_toxic": "Oui/Non/Partiellement",
  "toxic_details": "détails sur la toxicité et premiers secours",
  "is_invasive": "Oui/Non",
  "environmental_impact": "impact environnemental et agricole",
  "summary": "résumé en 2-3 phrases pour l'utilisateur"
}}
Réponds UNIQUEMENT avec le JSON, sans texte avant ou après."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1500
        )
        import json
        content = response.choices[0].message.content.strip()
        # Nettoyer si markdown code block
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        return json.loads(content)
    except Exception as e:
        return {"error": str(e), "summary": "Analyse IA indisponible pour le moment."}

def chat_with_agent(plant_context: dict, user_message: str, history: list) -> str:
    """Conversation contextuelle avec l'agent IA sur une plante."""
    context = f"""Contexte : plante analysée = {plant_context.get('scientific_name')} ({plant_context.get('common_name')}).
Rapport : {plant_context.get('ai_report', '')}"""

    messages = [{"role": "system", "content": SYSTEM_PROMPT + "\n\n" + context}]
    for msg in history[-6:]:  # garder les 6 derniers messages
        messages.append(msg)
    messages.append({"role": "user", "content": user_message})

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.5,
            max_tokens=800
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Erreur de l'agent IA : {str(e)}"
