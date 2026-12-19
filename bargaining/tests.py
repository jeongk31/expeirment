from otree.api import *
from . import *


class PlayerBot(Bot):
    cases = ['deal_exact', 'deal_slack', 'no_deal']

    def play_round(self):
        yield RoleReveal
        # send chat messages through the real live_method (bots cannot use the browser websocket)
        Chat.live_method(self.player, dict(type='send', text=f'hello from {self.player.id_in_group}'))
        Chat.live_method(self.player, dict(type='send', text='  is 50/50 ok?  '))
        Chat.live_method(self.player, dict(type='send', text='   '))     # blank: must be ignored
        yield Submission(Chat, check_html=False)  # page advances on its timer
        a = self.player.id_in_group == 1
        demands = {'deal_exact': (70, 30), 'deal_slack': (50, 30), 'no_deal': (70, 50)}[self.case]
        yield Demand, dict(demand=demands[0] if a else demands[1])
        if self.case == 'no_deal':
            expected = self.session.config["outside_option"] if a else 0
        else:
            expected = demands[0] if a else demands[1]
        assert self.player.payoff == expected, (self.case, self.player.id_in_group, self.player.payoff)
        yield Submission(Results, check_html=False)
        # one row per message, in the custom export
        rows = list(custom_export([self.player]))
        header, body = rows[0], rows[1:]
        mine = [r for r in body if r[header.index('sender_id_in_group')] == self.player.id_in_group]
        assert len(mine) == 2, mine                       # blank message ignored
        assert mine[1][header.index('text')] == 'is 50/50 ok?', mine[1]   # stripped
        assert all(len(r) == len(header) for r in body)
        assert self.player.n_msgs_sent == 2
        import os
        if os.environ.get('DUMP_GN'):
            open(os.environ['DUMP_GN'],'a').write(f"{self.player.group.pair_number}\n")
        if os.environ.get('DUMP_EXPORT') and self.player.id_in_group == 2:
            import csv
            with open(os.environ['DUMP_EXPORT'], 'w', newline='') as f:
                csv.writer(f).writerows(rows)
