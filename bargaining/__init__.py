from otree.api import *
import json
import random
import time
from datetime import datetime, timezone

doc = """
Unstructured bargaining with free chat.
Two players split a pie of 100 points. They chat freely for 5 minutes, then each privately submits a demand.
If demand_A + demand_B <= 100 each gets their demand; otherwise both get 0 -- except that Participant A receives a
publicly known outside option if there is no deal (session config `outside_option`, 0 = none).
"""


class C(BaseConstants):
    NAME_IN_URL = 'bargaining'
    PLAYERS_PER_GROUP = 2
    NUM_ROUNDS = 1
    A_ROLE = 'Participant A'
    B_ROLE = 'Participant B'
    MAX_MSG_LEN = 500


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pair_number = models.IntegerField(doc="1, 2, 3... in the order pairs were formed within the session")
    pie = models.IntegerField()
    outside_option = models.IntegerField(doc="Points Participant A gets if no deal (0 = none)")
    chat_start = models.FloatField(doc="Unix time the chat opened")
    n_messages = models.IntegerField(initial=0, doc="Number of chat messages sent in this group")
    deal = models.BooleanField(doc="True if demands sum to <= pie")
    demand_sum = models.IntegerField()


class Player(BasePlayer):
    demand = models.IntegerField(min=0, doc="Private demand (points)")
    demand_timed_out = models.BooleanField(initial=False)
    n_msgs_sent = models.IntegerField(initial=0)
    n_chars_sent = models.IntegerField(initial=0)
    role_name = models.StringField()

    def role(self):
        # oTree's built-in role: shows up as the `role` column in the data export
        return C.A_ROLE if self.id_in_group == 1 else C.B_ROLE


class Message(ExtraModel):
    """One chat message = one row (exported via custom_export, one row per message)."""
    group = models.Link(Group)
    sender = models.Link(Player)
    msg_n = models.IntegerField()
    t_seconds = models.FloatField()       # seconds since the chat opened (server time)
    sent_at = models.FloatField()         # unix time (server) the message was received
    text = models.LongStringField()


def chat_rows(group: Group):
    """Messages of a group in order, as plain dicts (for the pages)."""
    msgs = sorted(Message.filter(group=group), key=lambda m: m.msg_n)
    return [dict(msg_n=m.msg_n, t=m.t_seconds, sender=m.sender.id_in_group, text=m.text) for m in msgs]


def role_label(player: Player):
    return C.A_ROLE if player.id_in_group == 1 else C.B_ROLE


def set_payoffs(group: Group):
    a, b = group.get_players()
    for p in (a, b):
        p.role_name = role_label(p)
    group.demand_sum = a.demand + b.demand
    group.deal = group.demand_sum <= group.pie
    if group.deal:
        a.payoff, b.payoff = a.demand, b.demand
    else:
        a.payoff, b.payoff = group.outside_option, 0


def form_group(group: Group):
    """Runs when two players have been matched (arrival order). Randomises who is A/B and sets the group's parameters."""
    cfg = group.session.config
    players = group.get_players()
    random.shuffle(players)
    group.set_players(players)          # id_in_group 1 = Participant A (outside option holder)
    group.pair_number = 1 + sum(1 for g in group.subsession.get_groups() if g.field_maybe_none('pair_number') is not None)
    group.pie = cfg.get('total_pie', 100)
    group.outside_option = cfg.get('outside_option', 0)


def start_chat(group: Group):
    group.chat_start = time.time()


def chat_seconds(group: Group):
    return int(group.session.config.get('chat_seconds', 300))


def chat_remaining(group: Group):
    return chat_seconds(group) - (time.time() - group.chat_start)


# ---------------------------------------------------------------- PAGES

def params(player: Player):
    cfg = player.session.config
    return dict(
        pie=cfg.get('total_pie', 100),
        outside_option=cfg.get('outside_option', 0),
        has_outside=cfg.get('outside_option', 0) > 0,
        chat_minutes=round(cfg.get('chat_seconds', 300) / 60, 1),
    )


def params(player: Player):
    cfg = player.session.config
    return dict(
        pie=cfg.get('total_pie', 100),
        outside_option=cfg.get('outside_option', 0),
        has_outside=cfg.get('outside_option', 0) > 0,
        chat_minutes=round(cfg.get('chat_seconds', 300) / 60, 1),
    )


class MatchWait(WaitPage):
    """Pairs players in the order they arrive (no fixed number of participants needed)."""
    group_by_arrival_time = True
    after_all_players_arrive = form_group
    title_text = "Finding a partner"
    body_text = "Please wait while we match you with another participant. Keep this window open."


class RoleReveal(Page):
    @staticmethod
    def vars_for_template(player: Player):
        return dict(role=role_label(player), is_a=player.id_in_group == 1, **params(player))


class ChatWait(WaitPage):
    after_all_players_arrive = start_chat
    body_text = "Waiting for your partner to be ready..."


class Chat(Page):
    @staticmethod
    def get_timeout_seconds(player: Player):
        return max(1, int(chat_remaining(player.group)) + 1)

    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            role=role_label(player),
            is_a=player.id_in_group == 1,
            has_outside=player.group.outside_option > 0,
        )

    @staticmethod
    def js_vars(player: Player):
        return dict(
            my_id=player.id_in_group,
            remaining=max(0, int(chat_remaining(player.group))),
            max_len=C.MAX_MSG_LEN,
        )

    @staticmethod
    def live_method(player: Player, data):
        group = player.group
        if data.get('type') == 'send':
            now = time.time()
            text = (data.get('text') or '').strip()[:C.MAX_MSG_LEN]
            # server-side lock: no messages once the chat time is over
            if text and chat_remaining(group) > -2:
                group.n_messages += 1
                Message.create(group=group, sender=player, msg_n=group.n_messages,
                               t_seconds=round(now - group.chat_start, 1), sent_at=now, text=text)
                player.n_msgs_sent += 1
                player.n_chars_sent += len(text)
        # every player gets the full chat (the client marks own vs. partner's messages)
        log = chat_rows(group)
        return {p.id_in_group: dict(log=log) for p in group.get_players()}


class Demand(Page):
    form_model = 'player'
    form_fields = ['demand']

    @staticmethod
    def get_timeout_seconds(player: Player):
        return player.session.config.get('demand_seconds', 120)

    @staticmethod
    def vars_for_template(player: Player):
        g = player.group
        return dict(
            role=role_label(player),
            is_a=player.id_in_group == 1,
            has_outside=g.outside_option > 0,
            pie=g.pie,
            chat=chat_rows(g),
        )

    @staticmethod
    def error_message(player: Player, values):
        d = values['demand']
        if d is None or d < 0 or d > player.group.pie:
            return f"Your demand must be a whole number between 0 and {player.group.pie}."

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        if timeout_happened or player.field_maybe_none('demand') is None:
            player.demand = 0
            player.demand_timed_out = True


class ResultsWaitPage(WaitPage):
    after_all_players_arrive = set_payoffs
    body_text = "Waiting for your partner to submit a demand..."


class Results(Page):
    @staticmethod
    def vars_for_template(player: Player):
        g = player.group
        other = player.get_others_in_group()[0]
        return dict(
            role=role_label(player),
            is_a=player.id_in_group == 1,
            has_outside=g.outside_option > 0,
            my_demand=player.demand,
            other_demand=other.demand,
            deal=g.deal,
            demand_sum=g.demand_sum,
            pie=g.pie,
            points=int(player.payoff),
        )


def custom_export(players):
    """Chat log, ONE ROW PER MESSAGE (Data page -> Per-app -> `bargaining (custom_export)`).

    A communication episode = one pair's single chat = one oTree Group in this app. It is identified by
    (`session_code`, `group_number`); `group_number` = `group.pair_number` = the pair's number within the session
    (1, 2, 3, ... in the order pairs formed; also a column in the standard data). Within a group, `msg_n` (1, 2, 3, ... in server order) identifies the message.
    Join to the wide data on session_code + group_number (= group.pair_number), and to people on participant_code.
    Groups with no messages produce no rows.
    """
    yield ['session_code', 'group_number', 'msg_n', 't_seconds', 'timestamp_utc',
           'sender_participant_code', 'sender_id_in_group', 'sender_role',
           'receiver_participant_code', 'receiver_id_in_group', 'receiver_role',
           'text', 'n_chars', 'pie', 'outside_option']
    groups = {}
    for p in players:
        groups[p.group.id] = p.group
    for g in sorted(groups.values(), key=lambda g: g.id):
        by_id = {q.id_in_group: q for q in g.get_players()}
        for m in sorted(Message.filter(group=g), key=lambda m: m.msg_n):
            snd = m.sender.id_in_group
            rcv = 2 if snd == 1 else 1
            ts = datetime.fromtimestamp(m.sent_at, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
            yield [g.session.code, g.pair_number, m.msg_n, m.t_seconds, ts,
                   by_id[snd].participant.code, snd, C.A_ROLE if snd == 1 else C.B_ROLE,
                   by_id[rcv].participant.code, rcv, C.A_ROLE if rcv == 1 else C.B_ROLE,
                   m.text, len(m.text), g.pie, g.outside_option]


page_sequence = [MatchWait, RoleReveal, ChatWait, Chat, Demand, ResultsWaitPage, Results]
