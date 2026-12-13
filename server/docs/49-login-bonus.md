# Login bonus

The first menu page of a day is a login, and with it the player gets a daily bonus from a weekly table and, now and then, a total bonus for the number of days played. This page covers what the real server sends, what the client does with it and how our server answers. The bonus pop-up is drawn by `js/view/user/LoginBonusView.js`; `MyPage.js` decides when to show it.

Sources: the `MyPage` answer of 2026-11-16 in `data/sources/captures/training1/` (the only capture with a bonus), the `gameUser` of five later `MyPage` answers (2026-11-17, 11-24, 11-28), the master lists `loginBonusList` (28 rows) and `loginBonusTotalList` (204 rows), and the client code. **Verified** = seen there, **inferred** = our server's choice.

## What the real server does

- **The login happens with the first menu page of a Japan day (verified).** `gameUser.loginBonusGetAt` of the 2026-11-16 answer equals that page's time. A page later the same day carries no bonus fields.
- **Day counters (verified in all captured days).** `loginDayCount` went up by 1 per day (105, 106, 113, 117), `continuousLoginDayCount` as well (40, 41, 48, 52). `lastLoginDate` is today at 0:00 Japan time, `secondLastLoginDate` the previous login date.
- **The weekly bonus (verified).** `loginBonusList` is one table of seven days (`pattern`, `day`, `rewardCodes`; the master list has four patterns, `A1` to `A4`, 28 rows). `gameUser.loginBonusCount` is the day paid today, `loginBonusPattern` the table in use and `loginBonusPatternSetAt` when the week started. A week runs Monday to Sunday: the page of 2026-11-16 (a Monday) carries `loginBonusPeriod` "11/16〜11/22", and counts 1, 2, 2 and 6 were seen on 11-16, 11-17, 11-24 and 11-28. The week of 11-16 used `A1`, the week of 11-23 `A2` (verified).
- **The total bonus (verified).** `loginBonusTotalList` holds the milestones (day 3, 5, 7, 10, 20, 30, ... up to 2000). `gameUser.loginBonusTotalGetDay` is the last one paid (100 on 11-16, 110 from 11-21, the day `loginDayCount` reached it). The client shows the next milestone from the list and the ones paid today from `receivedLoginBonusTotalList` (client code).
- **The answer of the page that made the login** carries `loginBonusList`, `loginBonusTotalList` and `loginBonusPeriod` (verified), and `receivedLoginBonusTotalList` when a milestone was paid (client code). All of them are left out on every other page. The client opens its pop-up for any such list that is present, even an empty one, so an empty list gives a black screen (VM test 2026-11-15).
- **Reward codes** are `ITEM_<itemId>_<count>`, several separated by commas (`ITEM_GOLD_1000`, `ITEM_CURE_AP_100_1`, `ITEM_PRESENTED_MONEY_100`).
- **Not seen:** how the rewards reach the account. The client shows a "got items" pop-up, so they are probably paid straight into the items; no capture shows the change, and no present box entry was seen.

Other bonuses use the same page (comeback `Z1`, start dash `S1`, campaigns, lottery, the player's birthday, characters' birthdays); the `gameUser` carries their state. Our server builds none of them.

## Our server

Built 2026-11-28 (`src/offline_server/login.py`, tests `tests/test_login.py` and one page test in `tests/test_fixed_user.py`), not tested in the game yet.

- **When:** `MyPage` is the first menu page. The server runs the login there, before it reads the account models, so the items in the same answer are already paid. It is a login when the last login date (Japan date) is before today.
- **What it does:** counts the day (`loginDayCount`, `continuousLoginDayCount`: plus one if the last login was yesterday, else 1), moves the login dates, pays today's reward and every total milestone between the last paid one and the new `loginDayCount`, and answers the bonus fields only on this page.
- **Your decisions (2026-11-28):** the rewards are given to the account directly, not through the present box; only days with a login count (a skipped day gives no day and the streak restarts); the week changes on Monday 0:00 Japan time.
- **Weekly tables:** the first login of a week (Monday, or the first one ever) takes the next pattern in `rules/login.toml` (`A1`, `A2`, `A3`, `A4`, then round again) and pays day 1; the other days of the week count on from there. The order after `A2` is a guess (inferred).
- **The fixed user:** its `gameUser` starts with `lastLoginDate` yesterday and `loginDayCount` from `rules/fixed-user.toml` (0), so its first menu page is the first login. An existing fixed account keeps its old values: start with `--reset-fixed-user` to test the first login.
- **Data:** the tables are the master lists `loginBonusList` and `loginBonusTotalList`, read at start and when the rules change.
- **Not built:** the comeback, start dash, campaign, lottery and birthday bonuses.
- **Checked (2026-11-28):** on the real master lists with a temporary account, twelve simulated days: `A1` on a Sunday, `A2` from the Monday after, the milestones 3 and 5 paid once each, the periods "11/23〜11/29" and "11/30〜12/6".
