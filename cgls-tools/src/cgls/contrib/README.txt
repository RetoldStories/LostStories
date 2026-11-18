LOST STORIES: SHARING YOUR GAME DATA
====================================

Thank you for helping! This package contains a small program that looks at
your copy of Code Geass: Lost Stories and finds the game data you have but
the maintainer does not. It packs only that data into one file,
send-me.zip, which you then send to the maintainer.

You do not need to know anything about programming. Follow the steps below
one by one. It takes about 15 minutes the first time, most of it waiting.


WHAT IT DOES AND WHAT IT DOES NOT DO
------------------------------------

It does:
- read your game files (the game's program, videos, sounds and downloads)
  and compare them with the maintainer's list;
- read the game's own web cache (the copy the game's built-in browser keeps
  of the pages it showed you) and take out only game data: the game's web
  pages and pictures, game lists such as events and shop items, and the
  definitions of quests and story chapters;
- only if you ask for it: pack recordings of the game's traffic that you
  made with mitmproxy (see "RECORDINGS" below);
- write a report you can read, and send-me.zip with the new data.

It does NOT:
- need mitmproxy or any recording: the game files and the web cache are
  enough. Recordings are an extra for those who already make them.
- send anything anywhere. It only writes files on your PC. You decide
  whether to send send-me.zip.
- change, move or delete anything in your game folders.
- take personal data. Your account is never included: not your player
  name, player ID, comment, friends, guild, progress, items or purchases,
  and never your login or cookies (it does not even open them). As a last
  safety check, anything that contains your player name, comment or IDs is
  left out, and the report says how many items that were.

If you want to check what it found before sending, open report.txt, or
open send-me.zip like a folder (double-click it in Windows).


WHAT YOU NEED
-------------

- A Windows PC with the game installed through the DMM Game Player and
  played at least once.
- An internet connection for the first run (step 1 and step 4).
- About 1 GB of free disk space, more if you have many new game files.
- A program called "uv". It is free and open source, made by the company
  Astral. It downloads the right version of Python (the language the
  program is written in) and the one extra piece it needs (brotli, a
  compression library by Google) all by itself, and keeps them in its own
  folder. Nothing else is installed on your PC. The exact versions
  (Python 3.12, brotli 1.2.1) and their checksums are fixed in the file
  collect_game_data.py.lock, so everyone gets the same, checked files.
  More about uv: https://docs.astral.sh/uv/
  Its source code: https://github.com/astral-sh/uv


THE STEPS
---------

Step 1: Install uv (only once)

  a) Click the Start button, type "powershell" and open "Windows PowerShell".
     A blue or black window appears.
  b) Copy this line, paste it into the window (right-click pastes) and
     press Enter:

       winget install --id=astral-sh.uv -e

     If Windows asks for permission, allow it. When it says "Successfully
     installed", close the window.

     If "winget" is not found, use this line instead (it is the official
     installer from https://docs.astral.sh/uv/getting-started/installation/):

       powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

Step 2: Close the game

  Close Code Geass: Lost Stories if it is running. The DMM Game Player
  may stay open.

Step 3: Unpack this package

  Right-click the zip file you received, choose "Extract All...", and
  extract it to a simple place, for example C:\lost-stories
  Do NOT put it inside the game's folder.

  The folder now contains:
    collect_game_data.py         the program
    collect_game_data.py.lock    the exact versions it uses
    README.txt                   this text
    known-web-data-....json.gz   the maintainer's list of web data
    game-manifest-....tsv.gz     the maintainer's list of game files
                                 (may be missing; then game files are skipped)

Step 4: Run the program

  a) Open the folder C:\lost-stories in Windows Explorer.
  b) Click into the address bar at the top (where the folder path is
     shown), type  cmd  and press Enter. A black window opens, already in
     that folder.
  c) Type this line and press Enter:

       uv run collect_game_data.py

  The first time, uv first downloads Python and brotli (a minute or two).
  Then the program finds your game through the DMM Game Player and starts.
  Comparing the game files reads all of them (about 27 GB), which can take
  10 to 30 minutes. You can watch it count. Reading the web cache takes a
  few seconds.

Step 5: Read the report and send the file

  When it is done, the black window shows the report, and the folder
  C:\lost-stories now has a folder "lost-stories-data" with:
    report.txt    the report in plain words
    report.tsv    the full list of game files (for the maintainer)
    send-me.zip   everything new: send this file to the maintainer

  If the report says "Nothing new to send", there is no send-me.zip and
  you are done. Thank you all the same!

  Send send-me.zip the way you agreed with the maintainer. It can be large
  if it contains game files.


OPTIONS
-------

Add these to the line in step 4c, separated by spaces:

  --game "D:\Games\codegeass"   your game folder, if the program cannot
                                find it (the folder with ロススト.exe in it)
  --no-files                    skip the game files (only the web cache;
                                takes seconds)
  --no-cache                    skip the web cache (only the game files)
  --quick                       compare game files faster (trusts the
                                names and sizes of downloaded game data)
  --list-only                   write the reports only, no send-me.zip
  --captures "C:\lost-stories\recordings"
                                also pack your mitmproxy recordings from
                                that folder (see "RECORDINGS" below)
  --version                     show the program's version

Example:  uv run collect_game_data.py --no-files


RECORDINGS (OPTIONAL, FOR PEOPLE WHO USE MITMPROXY)
---------------------------------------------------

Why recordings are needed: the game talks to its server in two ways.
When it opens a screen (the quest list, the shop, the gacha), it asks the
server for that screen's data, and the game's built-in browser keeps a
copy in its web cache. That copy is what this program reads anyway.
But when you DO something (start a battle, finish it, watch a story
episode, pull the gacha, train a pilot, buy in a shop), the game sends
your action and the server answers with the result. Those answers are
never kept anywhere on your PC: they are used once and gone.

The server's answers to actions are the only place where this lives:
- the contents of every battle: the enemy waves, when and where enemies
  come in, their real strength, their skills and their behaviour, the
  traps on the map, and which enemies drop something;
- the results of a battle: rewards, drops, experience, the first-clear
  and mission rewards, and stamina spent;
- what finishing a story episode, a training or a quest gives, and what
  opens next;
- the results of gacha pulls, exchanges, shop purchases and other
  actions, as the server really sends them.

The game's own files do not contain any of this: without it, battles can
not be rebuilt once the official server is gone. To share it, the game's
traffic has to be recorded with mitmproxy, a free program that sits
between the game and its server and saves what they send each other into
a file ending in .flows.

Recording needs some setup (mitmproxy itself, its certificate, admin
rights). The project's guide "Capturing game data" explains it step by step
(docs/introduction/60-capturing-for-contributors.md; ask the maintainer
if you do not have it). mitmproxy itself: https://mitmproxy.org/
Only record if you are comfortable with that. Its step 6, making the
export, is not needed when you use this program: step 2 below does it.

IMPORTANT: a .flows file contains private data: your login ID, session
tokens, your player name, your chat. Never send a .flows file itself.

This program can pack your recordings safely:

  1. Put your .flows files into one folder, for example
     C:\lost-stories\recordings
  2. Run the program with that folder:

       uv run collect_game_data.py --captures "C:\lost-stories\recordings"

It reads the recordings on your PC and keeps only the game's answers and
requests, never the headers (where your login ID and tokens are). It leaves
out chat, payments, login and device reports completely. It masks every
person: all IDs, and the names and comments of you, your friends, guild
members and players in rankings. Anything that still contains your own
name or IDs is left out, and the report says how many files that were.
The cleaned recordings go into send-me.zip, in the folder "captures".

You do not need mitmproxy for this step, only for making the recordings.
Keep or delete the .flows files afterwards as you like, but keep them
private.


IF SOMETHING GOES WRONG
-----------------------

"'uv' is not recognized as an internal or external command"
  uv is not installed yet, or the window was opened before it was. Do
  step 1, then close the black window and open a new one (step 4).

"Game files skipped: the game folder was not found"
  Add your game folder with --game, see OPTIONS. In the DMM Game Player
  the game's settings show where it is installed.

"Web cache skipped: no cache found"
  The game has not been played on this PC yet, or under another Windows
  user. Play it once, close it, and run the program again.

"Web cache skipped: the package brotli is missing"
  You started the program with "python" instead of "uv run". Use the line
  from step 4c.

The window closes immediately or something else goes wrong
  Copy the text from the black window (select it with the mouse, then
  press Enter) and send it to the maintainer.


WITHOUT UV
----------

If you already have Python 3.12, you can skip uv:

  python -m pip install brotli
  python collect_game_data.py


AFTERWARDS
----------

You can delete the folder C:\lost-stories when the maintainer has your
file. uv keeps its downloads in its own cache; "uv cache clean" removes
them, and "winget uninstall astral-sh.uv" removes uv itself.
