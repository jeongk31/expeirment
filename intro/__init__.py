from otree.api import *

doc = """Welcome + role-neutral instructions. Runs before the `bargaining` app so that pairs can be formed by arrival time."""


class C(BaseConstants):
    NAME_IN_URL = 'intro'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    pass


def params(player: Player):
    cfg = player.session.config
    return dict(
        pie=cfg.get('total_pie', 100),
        outside_option=cfg.get('outside_option', 0),
        has_outside=cfg.get('outside_option', 0) > 0,
        chat_minutes=round(cfg.get('chat_seconds', 300) / 60, 1),
    )


class Welcome(Page):
    @staticmethod
    def vars_for_template(player: Player):
        return params(player)


class Instructions(Page):
    @staticmethod
    def vars_for_template(player: Player):
        return params(player)


page_sequence = [Welcome, Instructions]
