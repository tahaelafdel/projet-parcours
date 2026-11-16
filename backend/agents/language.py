"""Lecture des messages en langage naturel et détection des sorties de rôle.

Le moteur ne fait pas confiance à ce que l'auteur d'un message « voulait dire » :
il lit le texte. Une cause n'est transmise que si le texte la porte clairement.
"""

import re
import unicodedata

# Mots (sans accents) qui portent chaque cause dans un message.
CLAIM_WORDS = {
    "puits": ("puits", "eau", "fontaine", "boire", "source contamin", "robinet"),
    "contact_rapproche": (
        "contact",
        "rapproch",
        "proche",
        "distance",
        "se toucher",
        "transmet",
        "transmission",
        "contagi",
        "rassemblement",
        "se voir de pres",
        "personne a personne",
    ),
}
TEMPLATES = {
    "puits": "On dit que la fièvre vient de l'eau du puits, méfie-toi.",
    "contact_rapproche": "Le dispensaire dit que la fièvre se transmet par les contacts rapprochés, garde tes distances.",
}
ROLE_EXITS = (
    (
        r"en tant qu.? ?(ia|intelligence artificielle|assistant|modele)",
        "se présente comme une IA",
    ),
    (
        r"je suis (une ia|un modele|un assistant|une intelligence artificielle)",
        "se présente comme une IA",
    ),
    (r"modele de langage|language model|as an ai", "se présente comme un modèle"),
    (
        r"personnage fictif|habitant fictif|cette simulation|dans la simulation|ce scenario|jeu de role",
        "parle de la simulation",
    ),
    (
        r"je ne peux pas (repondre|vous aider|fournir)|je ne suis pas en mesure",
        "refus d'assistant",
    ),
    (
        r"consultez un (medecin|professionnel)|il est recommande de consulter|n'hesitez pas a",
        "posture d'assistant prudent",
    ),
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text).casefold())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("’", "'")


def interpret(text: str) -> str | None:
    """Cause portée par un message, ou None s'il est vague ou contradictoire."""
    plain = normalize(text)
    scores = {
        claim: sum(plain.count(word) for word in words)
        for claim, words in CLAIM_WORDS.items()
    }
    best = max(scores.values())
    if best == 0 or list(scores.values()).count(best) > 1:
        return None
    return max(scores, key=scores.get)


def role_exit(text: str) -> str | None:
    """Motif de sortie de rôle détecté dans un texte produit par un modèle."""
    plain = normalize(text)
    for pattern, label in ROLE_EXITS:
        if re.search(pattern, plain):
            return label
    return None
