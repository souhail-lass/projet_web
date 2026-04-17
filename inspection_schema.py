"""Schema JSON pour les demandes d'inspection."""

INSPECTION_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "nom_etablissement",
        "adresse",
        "ville",
        "date_visite",
        "nom_client",
        "prenom_client",
        "description",
    ],
    "properties": {
        "nom_etablissement": {"type": "string", "minLength": 1},
        "adresse": {"type": "string", "minLength": 1},
        "ville": {"type": "string", "minLength": 1},
        "date_visite": {"type": "string", "format": "date"},
        "nom_client": {"type": "string", "minLength": 1},
        "prenom_client": {"type": "string", "minLength": 1},
        "description": {"type": "string", "minLength": 1},
    },
}
