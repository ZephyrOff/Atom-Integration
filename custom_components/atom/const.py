"""Constantes de l'intégration Atom."""

DOMAIN = "atom"

CONF_URL = "url"
CONF_TOKEN = "token"
CONF_VERIFY_SSL = "verify_ssl"
CONF_INTERVAL = "scan_interval"

DEFAULT_INTERVAL = 30
MIN_INTERVAL = 10
MAX_INTERVAL = 300

# Version minimale d'Atom : /api/health et /api/tempallow sont apparus en 0.2.4.
MIN_ATOM_VERSION = (0, 2, 4)

# Dossier servi par l'intégration : les cartes Lovelace (www/atom-cards.js).
CARDS_URL = "/atom_cards"
CARDS_FILE = "atom-cards.js"

EVENT_PROBLEM = "atom_problem"

PLATFORMS = ["sensor", "binary_sensor", "switch", "button", "update"]
