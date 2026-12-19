from os import environ
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, '_templates')],
        'APP_DIRS': True,
    },
]

FOOTER_HTML = '© 2026 Social Science Experimental Lab | <a href="mailto:mayada@nyu.edu">Contact Us</a>'

# Session-config parameters (editable on the oTree "Configure" page before creating a session):
#   outside_option : points Participant A gets if there is NO deal (0 = nobody has an outside option)
#   chat_seconds   : length of the free chat (300 = 5 min)
#   demand_seconds : time limit for submitting the private demand
#   total_pie      : points to split
SESSION_CONFIGS = [
    dict(
        name='bargaining',
        display_name="Bargaining with Free Chat (pairs formed as people arrive; no outside option)",
        app_sequence=['intro', 'bargaining'],
        num_demo_participants=100,   # a ceiling: players are paired in arrival order, unused slots are ignored
        outside_option=0,            # 0 = no outside option (no deal = 0/0). Set e.g. 30 on the Configure page to give Participant A that outside option
        chat_seconds=300,
        demand_seconds=120,
        total_pie=100,
    ),
]

SESSION_CONFIG_DEFAULTS = dict(
    real_world_currency_per_point=0.10, participation_fee=0, doc=""
)

PARTICIPANT_FIELDS = []
SESSION_FIELDS = []

LANGUAGE_CODE = 'en'
REAL_WORLD_CURRENCY_CODE = 'USD'
USE_POINTS = True

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = environ.get('OTREE_ADMIN_PASSWORD')

DEMO_PAGE_INTRO_HTML = """ """

SECRET_KEY = environ.get('OTREE_SECRET_KEY', 'dev-only-key')
