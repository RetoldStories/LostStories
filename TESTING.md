# Testing the server

This page is for testers: people who set up our server on their own PC and play against it to find out where it behaves differently from the real game. It says how to get ready, how to report what you find, and what to try in each part of the game.

Our server is a prototype. Most of it was written from recordings of the real game and from the game's own code, but much of it has never been tried in the game, and some details are educated guesses. Your tests decide what gets fixed before we write the final server. **The battles matter most:** if they work, the final server is next.

## Before you start

1. **Set up the server** by following the [Quick start in the README](README.md#quick-start). If a step does not work as written, that is already a finding: please report it, with the step's number.
2. **Get the battle data.** Battles need a file that is not on GitHub, because it is the game's own content. Ask the maintainer for the zip, unzip it and put `battles.json` into `..\data\build\game-data\`, next to your copy of the project. The README in the zip says how to check it. Do not pass the file on.
3. **Do not run `cargo manager bootstrap battles`.** That step builds the battle data from recordings, which you do not have, so your copy of the file must stay as it came.
4. **Update from time to time** with `git pull` in the project folder. Write down the version you test with: `git log -1 --oneline` shows it.

### The test account

Everyone plays the same ready-made account: rank 20, three pilots and three Knightmare frames (KMFs), the main story cleared up to chapter 2-22, a million Sakuradite, 100 gacha tickets, 10 ★4 tickets, 10,000 of every medal, training items, and pizzas to refill stamina (ten small, five large).

**To start over** with a fresh account: close the game, stop the server (`Ctrl+C`), run `cargo manager user reset`, then start the server and the game again. Everything you did is gone after that, so note anything you want to report first.

### The day changes at 00:00 in Japan

Daily limits, daily missions and the login bonus start a new day at 00:00 Japan time (JST), which is 16:00 in Germany in winter (CET) and 17:00 in summer (CEST). Please do not change your PC's clock to test this: it can break the certificate and the game's own timers.

### Where the logs are

- **The server window** shows every request the game makes, and errors in red. The same goes into `server\data\server.log`.
- **`server\data\game.log`** holds the game's own log, sent over by our plugin.
- **The game's crash log** is `%USERPROFILE%\AppData\LocalLow\dmm\ロススト\Player.log`. It is rewritten at every game start, so copy it before you start the game again.

## How to report

Report on **Discord** to the maintainer, or open an [issue on GitHub](https://github.com/RetoldStories/LostStories/issues) (a template for test reports is still to come). Please write **one report per problem**, with:

- the part of the game (for example "Shop" or "Battle 3-5") and your version (`git log -1 --oneline`),
- the steps that led to it,
- what you expected, and what happened instead,
- the lines from the server window around that moment, or `server\data\server.log`,
- for a crash or a freeze, `Player.log` and `server\data\game.log`,
- a screenshot, if it helps. Crop or blur your Windows user name if it shows.

**What works is worth reporting too.** "Won battle 3-5, the rewards and the clear rank looked right" tells us as much as a bug report. A short list per session is plenty.

Popups from our server are in Japanese like the game's own. The common ones: `このバトルは準備中です。` "this battle is not ready yet" (no battle data), `アイテムが足りません。` "not enough items".

**Never send** your web cache copy, your certificate files, recordings (`.flows`) or anything from `..\data\` other than the logs named above: they can hold your account's data.

## What not to report

These are known and not built yet, so please leave them out:

- **The arena, guilds, new accounts and the tutorial.** You always play the one test account.
- **Battles of quests we have no data for.** They are refused with `このバトルは準備中です。`. That is expected. The list of missing battles is in [Missing battles](docs/project/95-missing-battles.md).
- **Guild and arena missions** stay at 0.
- **Event expeditions** (those of side stories). Only the permanent areas are built.
- **Login bonus extras:** the comeback, start dash, campaign, lottery and birthday bonuses.
- **Gacha step-ups** (banners whose price rises with each pull) and the limit on how many KMFs you can hold.
- **Shop items with a condition** (a league rank and so on) stay locked.
- **Present box pages and expiry:** everything shows on page 1, and nothing expires.

## What to test

Each part lists what to try and what should happen. Points marked **(guess)** are where our server guesses because no recording showed the real answer: please look closely there and say if the game behaves oddly or differently from what you remember.

### 1. Battles (most important)

1. **Start a battle** of a quest that is open, with each of your decks. The battle should load with the right map and enemies.
2. **Win.** The result screen should show the clear rank, the missions (stars) you met, the rewards and the drops. The quest becomes cleared and the next one opens.
3. **Lose or retire.** Nothing is paid and no stamina is used, and the quest stays as it was. The plain retry the game then offers is free.
4. **Retry weakened after a loss** (offered only for main story quests on normal difficulty). The enemies should be weaker. It costs one retry key, or 50 Sakuradite without one; the test account has no keys, so it should take the Sakuradite **(guess)**.
5. **Stamina** is used when the battle ends, not when it starts. When it runs out, refill it with a pizza: a small one gives 50, a large one 100.
6. **Drops:** each enemy has about a one-in-three chance to drop an item from the quest's drop list **(guess)**. Report if drops look far too rare, too common, or never change.
7. **Skip a cleared quest.** A skip needs a skip ticket, and the test account starts without one, so the game should say `アイテムが足りません。`. If you get tickets later (login bonus, missions), try a skip: it pays the rewards and drops at once and uses stamina.
8. **Main story, side stories, entangle quests and the daily quests** each once, if you can reach them.
9. **A quest with no data** should show `このバトルは準備中です。` and nothing else. A freeze or a crash there is a bug.
10. **Pilots flying their own KMF** should have their skills one level higher in battle.

### 2. Quests and daily quests

1. **The quest screens** (main story, side stories, entangle, events) list the chapters and quests. Cleared quests show as cleared, new ones as new.
2. **Story episodes** play and then count as cleared, opening what comes after them.
3. **Daily quests:** each type can be cleared three times a day, all difficulty tiers together; a loss does not count **(guess)**. The fourth try should be refused.
4. **The drop boost** for daily quests doubles the drops and uses one boost item.

### 3. Login bonus

1. The first time you reach the main menu on a new day (after 00:00 JST), the login bonus popup shows and pays the day's reward.
2. On following days the weekly table goes on. On a Monday a new weekly table starts.
3. After some days played, a total bonus pays out for the number of days.

### 4. Free gacha pulls and the gacha history

1. **The free daily pull** on the standard banner: once a day.
2. **The free 10-pull** of the event banner: once a day. Days you do not use it are kept.
3. **The gacha history** lists your pulls with their cards.
4. Paying: free Sakuradite is spent first, then the bought kinds **(guess)**.
5. A pilot you did not own before also brings its character and default costume **(guess)**.

### 5. Shop

1. **Buy items** with each currency: event, scout, arena, expedition and guild medals, tickets and Sakuradite.
2. Items with a limit count down, and the weekly and monthly limits come back after the reset.
3. A shop shows from its start date until its close date **(guess)**.

### 6. Pilot upgrades

1. **Experience:** raise a pilot's level with experience items.
2. **Trust:** each trust item gives 50 points; the ranks need 100, 150, 200 and 250 points.
3. **Limit break** raises the level cap.
4. **Features:** unlock them.
5. **Revision** (awakening) raises the stats.
6. **Favorite** a pilot and take it back.

### 7. Pilot costumes

1. **Dress a pilot** in another costume. It should show on the pilot screens.
2. **Bookmark a costume** for a character, and remove the bookmark.

### 8. Missions

1. The mission screen shows the beginner, daily, weekly, total, side, entangle and event lists with your progress.
2. **Receive a reward** of a cleared mission, singly and all at once.
3. **Progress counts up** when you do the thing a mission asks for: clear quests, upgrade pilots, develop KMFs, pull on the gacha, defeat enemies, earn chapter stars. The counts of ten-pulls and of skipped daily quests are a **(guess)**.

### 9. Expeditions

1. **The permanent areas** show. Send one out: one sortie a day, and only one area out at a time.
2. **Fight the stages** one after the other with the expedition deck. The pilots' HP carries over from stage to stage.
3. **Each stage pays** expedition medals and an item the first time.
4. **After the last stage** the area counts as cleared **(guess)**.
5. **Skip a cleared area**, and **skip all** stages left **(guess)**.
6. **Come back without a clear**: all stages go back to not played, and the HP carry-over ends **(guess)**.

### 10. KMF screens

1. **Storage:** carry KMFs into the storage and out again.
2. **Dismantle** a KMF: it gives one core luminous of its kind.
3. **Development:** start one from a core, finish it early for Sakuradite (5 for every 15 minutes left), and collect it **(guess)**.
4. **Convert core luminous** into common keys, one for one **(guess)**.
5. **The archive:** the "new" marker goes away after you look at a KMF **(guess)**.
6. **Paint** a KMF, mark it as a favorite, lock and unlock it.
7. **Weapons:** select another weapon, unlock one, revise it. Revisions should raise the stats.

### 11. Profile settings

All of these come from the game's code alone, so every answer is a **(guess)**:

1. Change your **name** and **comment**.
2. Set **sex** and **birthday**.
3. Choose an **emblem**, the **menu music** and the **background**.
4. Choose the **pilots and KMFs shown at home**.

### 12. Quick check of what already worked

These were tried in the game before. A short pass after each update is enough:

1. **Main menu and profile:** the game starts and reaches the main menu.
2. **Training:** start, finish early, collect; the room bonuses. Also **reset a room**, which was never tried.
3. **Gacha** on several banners, a 10-pull, the ★4 and normal ticket banners, and the **gacha exchange**.
4. **Present box:** receive all, and also **receive a single present** and a present pilot you do not own yet (both never tried). The menu badge should show new presents.
5. **Decks:** build and save decks, **rename a deck**, and leave and reopen the deck screen (the last two never tried).
