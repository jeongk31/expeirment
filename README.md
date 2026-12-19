# Unstructured Bargaining with Free Chat

Two players split **100 points**. They chat freely for 5 minutes, then each submits a **private demand** (0-100).

- Demands sum to **<= 100**: each gets what they demanded.
- Demands sum to **> 100**: no deal. Both get 0. (Optional: set `outside_option` > 0 and Participant A instead gets that publicly known amount on no deal, e.g. 30. **Default is no outside option.**)

With an outside option (off by default), the chat is partly a negotiation over bargaining power: is A's 30 a floor that justifies a larger share, or irrelevant to a fair split?

## Session config (`settings.py`) - one config, one link
`bargaining`: pairs are formed **as people arrive** (`group_by_arrival_time`), so there is no fixed number of participants.
Create one session with a high ceiling (e.g. 100) and share the **session-wide link**; unused slots never show up in the data.
Editable on the oTree *Configure* page: `outside_option` (points A gets with no deal; **default 0 = no outside option**, no deal means both get 0; set e.g. 30 to give A an outside option),
`chat_seconds` (300 = 5 min), `demand_seconds` (2 min), `total_pie` (100). The outside option is described to **both** players.

## Flow
`intro app: Welcome -> Instructions` then `bargaining app: MatchWait (pairs by arrival) -> RoleReveal -> ChatWait -> Chat (timed) -> Demand (private) -> ResultsWaitPage -> Results`

- (oTree needs the arrival-time wait page first in its app, hence the separate `intro` app.) Instructions come *before* matching and are role-neutral; roles are **randomly** assigned when a pair forms (id_in_group 1 = **Participant A**, the one who would hold the outside option if one is set).
- The chat timer starts when **both** players have clicked Next on the role page (`Group.chat_start`), so both see the same clock. The server rejects messages after time is up; the page advances automatically.
- If a player does not submit a demand in time, demand = 0 and `demand_timed_out = True`.
- Caveats: with an **odd** number of arrivals the last person waits for a partner indefinitely (close the study or pair them by hand). If someone drops out after being matched, their partner's demand times out normally but the chat will be one-sided.

## Data
- **Data -> All apps - wide / Player**: `demand`, `demand_timed_out`, `n_msgs_sent`, `n_chars_sent`, `role_name`, `payoff`; group fields `pair_number`, `pie`, `outside_option`, `deal`, `demand_sum`, `n_messages` (the chat itself is **not** in the wide data: it lives in the per-message custom export).
- **Data page (/export) -> Per-app table -> row `bargaining (custom_export)` -> Plain or Excel**: the chat, **one row per message**. Columns: `session_code, group_number, msg_n, t_seconds, timestamp_utc, sender_participant_code, sender_id_in_group, sender_role, receiver_participant_code, receiver_id_in_group, receiver_role, text, n_chars, pie, outside_option`.
  - **One communication episode = one pair's single chat = one oTree Group**, identified by **`session_code` + `group_number`** (`group_number` = `group.pair_number`, the pair's number within the session: 1, 2, 3... in the order pairs formed; it is also a column in the standard data).
  - **One message** is identified by (`session_code`, `group_number`, `msg_n`); `msg_n` is 1, 2, 3... in server order, `t_seconds` = seconds since the chat opened.
  - Join to demands/payoffs (wide data) on `session_code` + `group_number`; to people on `participant_code`. Pairs with no messages have no rows.

## Run
oTree 5.11.4 needs **SQLAlchemy 1.3.22**; a newer one fails with `Textual column expression 'id' should be explicitly declared`
when creating a session. Use a dedicated environment (kept outside this folder because the folder name has a space, which breaks venv launchers):
```
python3 -m venv ~/.venvs/unstructured_bargaining
~/.venvs/unstructured_bargaining/bin/pip install -r requirements.txt
~/.venvs/unstructured_bargaining/bin/otree devserver 8010        # local; open the demo link in two windows to chat with yourself
~/.venvs/unstructured_bargaining/bin/otree test bargaining 6     # bots (chat itself is not simulated by bots)
```

## Deploy on Railway (24/7)
oTree needs a long-running server with websockets, so use Railway (not Vercel/serverless). Files included: `Procfile`, `railway.json` (start command `otree prodserver $PORT`), `.python-version` (3.12), `.env.example`.
1. Put **this folder as the root of its own git repo** and push it to GitHub (the folder currently sits inside a larger repo; deploy from a repo whose root contains `settings.py`).
2. Railway -> New Project -> Deploy from GitHub repo.
3. In the project add the **PostgreSQL** plugin (Railway then sets `DATABASE_URL` automatically for the service; make sure it is referenced by the service).
4. Service **Variables**: `OTREE_PRODUCTION=1`, `OTREE_AUTH_LEVEL=STUDY`, `OTREE_ADMIN_PASSWORD=<password>`, `OTREE_SECRET_KEY=<random string>`.
5. Settings -> Networking -> **Generate Domain**. Keep **exactly one replica** (the chat uses oTree's in-process channel layer).
6. First deploy only: open a shell on the service (`railway run otree resetdb` or the Railway shell) and run `otree resetdb --noinput` to create the tables. This **deletes all data**, so never run it after real sessions (download data first).
7. Open `https://<your-domain>/`, log in as `admin`, create the session `bargaining` (set the ceiling to e.g. 100) and share the session-wide link.
Before going live set `real_world_currency_per_point` and `participation_fee` in `settings.py`.

## After every code update on a server: reset the database
oTree does not migrate an existing database. If you redeploy code that adds/removes/renames a field or model, creating a session fails with an error like `column "pair_number" of relation "bargaining_group" does not exist`. Fix: download any data you need, then run `otree resetdb --noinput` on the server (Heroku: `heroku run otree resetdb --noinput -a <app>`; Railway: `railway run otree resetdb --noinput`). This **deletes all data** on that server, so never do it between real sessions and the data download.
