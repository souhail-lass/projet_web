"""Schema JSON pour les profils utilisateur."""

UTILISATEUR_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "nom_complet",
        "courriel",
        "mot_de_passe",
        "etablissements_surveilles",
    ],
    "properties": {
        "nom_complet": {"type": "string", "minLength": 1},
        "courriel": {
            "type": "string",
            "format": "email",
            "minLength": 1,
        },
        "mot_de_passe": {"type": "string", "minLength": 8},
        "etablissements_surveilles": {
            "type": "array",
            "items": {"type": "string", "minLength": 1},
        },
    },
}
