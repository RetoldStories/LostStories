LOST STORIES: SHARING YOUR GAME DATA
====================================

Thank you for helping! This package contains a small program that looks at
your copy of Code Geass: Lost Stories and finds the game data you have but
the maintainer does not. It packs only that data into one file,
send-me.zip, which you then upload to a file hoster of your choice (for
example MEGA or MediaFire) and send the link to the maintainer.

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
  enough. Recordings are an extra, and they need more setup (admin rights
  and a certificate), so read the section before you decide.
- send anything anywhere. It only writes files on your PC. You decide
  whether to send send-me.zip.
- change, move or delete anything in your game folders.
- put personal data into send-me.zip. Collecting (setup.ps1 menu choice 1)
  never includes your account: not your player name, player ID, comment,
  friends, guild, progress, items or purchases, and never your login or
  cookies (collecting does not even open them). As a last safety check,
  anything that contains your player name, comment or IDs is left out, and
  the report says how many items that were.

If you want to check what it found before sending, open report.txt, or
open send-me.zip like a folder (double-click it in Windows).

The other menu choices are for you, not for the maintainer. Two of them DO
read your own data on purpose and write PRIVATE files that stay on your PC:
choice 2 saves what your account holds (and your login), choice 4 backs up
your login. Never send those files to anyone, not even to the maintainer.
Both refuse a folder that holds a send-me.zip, so they cannot end up in it.


WHAT YOU NEED
-------------

- A Windows PC with the game installed and
  played at least once.
- Windows 10 or 11. Administrator rights are needed only for recording
  (optional, see "RECORDINGS"), not for the rest. winget (part of current
  Windows 10 and 11) installs uv; without it there is a second way.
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


THE EASY WAY: setup.ps1
-----------------------

The folder contains a script, setup.ps1, that does everything in "THE STEPS"
below for you: it installs uv, optionally sets up recording, and runs the
program. It explains each step before it does it, and it never changes
anything on your PC without a typed "y". It sends nothing anywhere, and it
only runs the programs it names in its explanations. If you prefer to do it
all by hand, skip to "THE STEPS": they are exactly what the script does.

How to start it

  a) Close the game. Unpack this package (step 3 below).
  b) Open the folder in Windows Explorer, click into the address bar, type
     powershell and press Enter. A PowerShell window opens in that folder.
     A normal window is right: the script itself needs no administrator
     rights. Only the recording window needs them, and the script opens
     that one for you after asking (see "-Record").
  c) Run:

       powershell -ExecutionPolicy Bypass -File .\setup.ps1

     It shows a menu. Type the number of what you want and press Enter:

       1  Collect game data for the maintainer (send-me.zip)
       2  Save what my account holds (PRIVATE, stays on this PC)
       3  Back up the game (7-Zip parts, about 26 GB)
       4  Back up my own data: login and registry key (PRIVATE zip)
       5  Restore a game backup or my own data
       6  Remove the mitmproxy certificate (if you ever recorded)
       7  Uninstall what this script installed
       0  Nothing, quit

     1 is what this package is mainly for; 2 to 5 are described in the
     sections at the end of this file. Each choice first installs uv if you
     do not have it, then asks before every step, like the rest of the script.

Why "-ExecutionPolicy Bypass": the script is not digitally signed, so by
default Windows refuses to run it ("running scripts is disabled on this
system"). This option lifts that for this one run only; it changes no
setting on your PC. The script works with Windows PowerShell 5.1 (the one
that comes with Windows 10 and 11) and with PowerShell 7.

How it talks to you

  - It starts with a welcome and a numbered outline of what it will do. Then
    it asks "Would you like to see a more detailed list of what I will do?"
    and, after that, "Ready to continue?". Answering n there stops it with
    "no changes have been made".
  - Every step starts with a line beginning "~~>" and a few lines that say
    what it does, why, where the software comes from (with links to its
    source code) and how to undo it. Then it asks you.
  - You answer with y or n and Enter. There is no default: Enter alone is
    not an answer, and anything else is asked again.
  - n skips an optional step. If a step is needed for the rest, n stops the
    script with a message that says what you can do instead; the step you
    declined has changed nothing.
  - It never assumes an answer. If it cannot ask you (for example because it
    was started from another program, with no terminal), it stops with the
    message "There is no terminal to ask you in", unless you add -Yes.
  - At the end it prints "Reminders": things to remember (for example "the
    certificate is still trusted, remove it") and what to send to the
    maintainer. If something goes wrong it prints "oh no!", the error and a
    request to copy all the text of the window and send it to the
    maintainer. It sends nothing itself.

What it does, mode by mode

You start exactly one mode (or none, for the menu). Each mode asks before
every step. The numbers below are this file's, not the menu's.

1) Menu choice 1, or the option -Collect: the guided setup.

   Step uv. If uv is already installed (found on your PATH or in one of its
   usual folders), it says so and goes on. Otherwise it shows the command
   "winget install --id=astral-sh.uv -e" and asks. uv comes from the winget
   community repository; it is free and open source (made by Astral,
   https://github.com/astral-sh/uv). If winget is missing or did not work,
   it offers uv's official installer instead, and asks separately: it
   downloads https://astral.sh/uv/install.ps1 and runs it; that puts uv in
   %USERPROFILE%\.local\bin and adds that folder to your user PATH. If you
   decline both, it stops and points you to
   https://docs.astral.sh/uv/getting-started/installation/ . After either
   install it looks for uv again, and reminds you that PowerShell windows
   that were already open do not see uv until they are restarted.

   Step "Optional: set up recording". It explains what recordings are for
   and asks whether you want mitmproxy installed and its certificate made
   (the two steps below). Say n if you only want to share game files and
   cache data; you can do it later with -Record. It does NOT trust the
   certificate: that is a separate command.

   Step "look for game data and pack it". It reminds you to close the game
   and that comparing the game files reads about 27 GB (10 to 30 minutes;
   the first start also downloads Python and brotli), then asks and runs
   "uv run collect_game_data.py" in the folder of the script. The result is
   in the folder lost-stories-data next to the script: report.txt (read it)
   and send-me.zip. If you gave -Game, it passes it on as --game.

2) The mitmproxy step (used by the guided setup and by -Record).

   mitmproxy is the free, open source program that records the game's
   traffic (https://mitmproxy.org, source
   https://github.com/mitmproxy/mitmproxy). The script installs version
   12.3.1 into its own folder, mitmproxy-env, inside the recording folder
   (default C:\lost-stories-capture, change it with -Folder), using uv:
   "uv venv" (only if the folder does not exist yet) and "uv pip install
   --python <folder> mitmproxy==12.3.1". Nothing else on your PC changes.
   If that exact version is already there, the step is skipped; if another
   version is there, the script warns and asks before installing 12.3.1
   into it. Afterwards it runs "mitmdump --version" and stops with an error
   if it does not report 12.3.1. Undo: delete the mitmproxy-env folder, or
   run -Uninstall.

3) The certificate step (used by the guided setup and by -Record).

   mitmproxy makes its own certificate the first time it runs. If
   %USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer exists already, the step
   is skipped. Otherwise the script warns you that this folder also holds
   the certificate's SECRET KEY and must never be shared, asks, then starts
   mitmdump hidden (it listens on your own PC only, 127.0.0.1), waits up to
   30 seconds until the file appears, and stops it again. Making the
   certificate does not make your PC trust it.

4) -TrustCertificate: trust the certificate.

   Needs the certificate file from step 3; if it is missing the script says
   so and stops. If your Windows user already trusts it, it says "nothing
   to do". Otherwise it explains that the game only talks to servers it
   trusts, shows the certificate's thumbprint, and says exactly what it
   will do: add the file to the "Trusted Root Certification Authorities" of
   YOUR Windows user (not the whole PC). Windows then shows a security
   warning: click Yes. The script warns that while the certificate is
   trusted and mitmproxy is running, mitmproxy can read this PC's secure
   connections, and that you must remove it right after recording. After
   adding it, it checks that the certificate really is trusted (it fails
   if you clicked No) and finishes with a reminder to remove it.

5) -Record: record, pack, clean up.

   a) It makes sure uv, mitmproxy and the certificate exist (the steps
      above, skipped where already done).
   b) It checks that your Windows user trusts the certificate. If not, it
      stops and tells you to run (as in "How to start it"):
        powershell -ExecutionPolicy Bypass -File .\setup.ps1 -TrustCertificate
      first.
   c) It shows the warnings (your account, your decision; the terms of
      service; only play normally; never send the .flows file) and asks
      "I understand and want to record. Continue?".
   d) It asks for a name for the recording (letters, digits, - and _, for
      example battle-4-24-3; Enter accepts recording-<date>-<time>). The
      recording is saved as <name>.flows in the recording folder.
   e) It explains what is about to happen and asks "Open the administrator
      window and start recording?". If you say y, Windows asks "Do you want
      to allow this app to make changes?": click Yes. A second PowerShell
      window opens as administrator and runs mitmweb (the same command as
      step R3 below: only the game's built-in browser, only the game
      server app.lost-stories.net). A browser tab opens with mitmweb's
      view. The script waits. Leave that window open, then:
        - start the game, AFTER mitmweb is
          running, and play what you want to record;
        - when you are done, close the game, click into the administrator
          window, press Ctrl+C, then Enter to close it.
      The window is always separate, even if you started the script as
      administrator, so Ctrl+C there does not stop the script.
      If you say n, the script prints the exact command to run yourself in
      a PowerShell "as administrator", and waits for you to press Enter
      when you have stopped it.
   f) If no .flows file (or an empty one) is there afterwards, it reminds
      you to check that the game was started after mitmweb, and skips
      packing. Otherwise it explains what the cleaning removes (see step
      R6) and asks "Pack only the recording?": y packs just the recording
      (seconds, adds --no-files --no-cache), n also compares your game
      files (10 to 30 minutes). It then asks "Run the collector now?" and
      runs it with --captures <recording folder>. Look through
      lost-stories-data\send-me.zip before sending it (step R6).
   g) If the certificate is still trusted, it offers to remove it right
      away (the next mode). Say y.

6) -RemoveCertificate: remove the certificate.

   Lists every certificate in your user's trusted roots whose name contains
   "mitmproxy" (name, thumbprint, expiry date) and asks before removing
   them. Windows may ask you to confirm: click Yes. Afterwards it checks
   that none is left. If you say n, it reminds you that the certificate
   stays trusted until you remove it.

7) -Uninstall: undo what the script installed.

   It reads its receipt (see below) and asks for each item:
   - the certificate, as in -RemoveCertificate (it can do this even
     without a receipt);
   - the mitmproxy-env folder, only if it really is a Python environment
     (it contains pyvenv.cfg), so it cannot delete the wrong folder; your
     recordings in the folder around it stay;
   - %USERPROFILE%\.mitmproxy (the certificate and its secret key), only if
     the script created it, never if it was already there;
   - uv: if the script installed it with winget, it offers "winget
     uninstall --id astral-sh.uv -e". If the script used uv's official
     installer, it prints how to remove it by hand ("uv cache clean", then
     delete uv.exe, uvx.exe and uvw.exe in %USERPROFILE%\.local\bin). If uv
     was on your PC before, it leaves it alone.
   It never deletes your recordings (.flows), lost-stories-data or your
   game folders. When nothing is left to undo, it deletes its receipt.

Options

  -Yes       answers y to every question, for unattended use. It prints each
             question with "y (-Yes)" so you can see what was answered.
             Without -Yes and without a terminal, the script stops. There is
             nobody to pick from the menu then, so -Yes without a mode runs
             the guided setup (menu choice 1).
  -WhatIf    a dry run: it walks through every step, says "[WhatIf] would:
             ..." for each change, and changes nothing. Use it to see what
             the script would do. With -Yes as well, the dry run needs no
             typing:  powershell -ExecutionPolicy Bypass -File .\setup.ps1
             -WhatIf -Yes
  -Folder    where mitmproxy and the recordings live (default
             C:\lost-stories-capture).
  -Game      the game's install folder, if the program cannot find it (the
             folder with ロススト.exe); passed on as --game.

The receipt

The script writes down what it did in
%LOCALAPPDATA%\lost-stories-setup\receipt.json: whether it installed uv
(and how), where mitmproxy is, the certificate's thumbprint, whether it
created %USERPROFILE%\.mitmproxy, the version of the script and the time.
Only -Uninstall reads it. Nothing is ever sent from it. A dry run (-WhatIf)
writes nothing.

If the script stops or complains

  "running scripts is disabled on this system"
      You left out -ExecutionPolicy Bypass, see "How to start it".
  "There is no terminal to ask you in"
      Start it in a normal PowerShell window (not from another program), or
      add -Yes.
  "winget finished but uv was not found" / "uv was installed but I cannot
  find it"
      Close the window, open a new PowerShell in the folder, run it again.
  "collect_game_data.py must be next to this script"
      Unpack the whole package into one folder (step 3).
  "The certificate was not added" / "A mitmproxy certificate is still
  there"
      You clicked No in the Windows warning. Run the same command again and
      click Yes.
  "mitmdump did not create ... within 30 seconds"
      Run it again. If it keeps failing, do the steps by hand (RECORDINGS,
      step R2).
  "The mitmproxy certificate is not trusted ... yet"
      Run this first:
        powershell -ExecutionPolicy Bypass -File .\setup.ps1 -TrustCertificate
  Anything else
      Copy ALL the text of the window (select it with the mouse, then press
      Enter) and send it to the maintainer.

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

  Close Code Geass: Lost Stories if it is running. 

Step 3: Unpack this package

  Right-click the zip file you received, choose "Extract All...", and
  extract it to a simple place, for example C:\lost-stories
  Do NOT put it inside the game's folder.

  The folder now contains:
    collect_game_data.py         the program
    collect_game_data.py.lock    the exact versions it uses
    README.txt                   this text
    setup.ps1                    guided setup (see "THE EASY WAY")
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
  Then the program finds your game and starts.
  Comparing the game files reads all of them (about 27 GB), which can take
  10 to 30 minutes. You can watch it count. Reading the web cache takes a
  few seconds.

Step 5: Read the report and send the file

  When it is done, the black window shows the report, and the folder
  C:\lost-stories now has a folder "lost-stories-data" with:
    report.txt    the report in plain words
    report.tsv    the full list of game files (for the maintainer)
    send-me.zip   everything new: upload this file (see below)

  If the report says "Nothing new to send", there is no send-me.zip and
  you are done. Thank you all the same!

  Upload send-me.zip to a file hoster of your choice, for example MEGA
  or MediaFire, and send the download link to the maintainer. Look through
  the zip first (see above). Set the link so that only people who have it
  can open it, and send it to the maintainer only; do not post it in public.
  The file can be large if it contains game files. Delete it from the
  hoster once the maintainer has it.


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
  --captures "C:\lost-stories-capture"
                                also pack your mitmproxy recordings from
                                that folder (see "RECORDINGS" below)
  --out "D:\somewhere"          write the result into another folder
                                (not inside a game folder)
  --version                     show the program's version

Example:  uv run collect_game_data.py --no-files


RECORDINGS (OPTIONAL, NEEDS ADMIN RIGHTS AND A CERTIFICATE)
-----------------------------------------------------------

Why recordings are needed: when the game opens a screen (the quest list,
the shop, the gacha), the server's answer is kept in the game's web cache,
and this program reads that anyway. But when you DO something (start or
finish a battle, watch a story episode, pull the gacha, train, buy), the
server answers with the result, and that answer is never kept on your PC.

Those answers are the only place where this lives:
- the contents of every battle: enemy waves, their real strength, skills
  and behaviour, traps, and which enemies drop something;
- the results of a battle: rewards, drops, experience, first-clear and
  mission rewards, stamina spent;
- what finishing a story episode, a training or a quest gives, and what
  opens next;
- the real results of gacha pulls, exchanges and purchases.

The game's own files contain none of it. Without it the battles cannot be
rebuilt once the official servers are gone.

To record, you use mitmproxy, a free program that listens to the game's
traffic and saves it into a file ending in .flows. It only listens: it
does not change the game, sends nothing extra to the server and does not
touch your game files.

Please read this first:
- It is your account and your decision. Recording the game's traffic may
  go against the game's terms of service, and nobody can promise it is
  without risk for your account. Only do it if you are fine with that.
- A .flows file contains private data: your login ID, session tokens, your
  player name and your chat. NEVER send a .flows file. This program makes
  a cleaned copy for you (step R6), and that is what you send.
- Only play normally. mitmproxy can also change or repeat requests. Never
  use that against the real server: it would be cheating and could get
  your account banned.
- You need ADMINISTRATOR rights for the recording (step R3), and you must
  install mitmproxy's certificate on your PC for it (step R2). While that
  certificate is installed, mitmproxy could read your PC's secure
  connections, so you must REMOVE IT AFTERWARDS (step R7).

What you need: Windows 10 or 11, the game working, uv (step 1 above), and about 15 minutes for the setup.

The easy way: setup.ps1 (see "THE EASY WAY") does steps R1 to R8 for you,
with an explanation and a y/n question before each:

Start it each time as  powershell -ExecutionPolicy Bypass -File .\setup.ps1
followed by one of these options (without -ExecutionPolicy Bypass Windows
refuses to run the script, see "How to start it"):

  -TrustCertificate     once, before recording (step R2)
  -Record               installs mitmproxy if needed, opens the
                        administrator window for you (step R3),
                        packs the recording (step R6) and offers
                        to remove the certificate (step R7)
  -RemoveCertificate    removes the certificate (step R7) if you
                        skipped it or answered n

The steps below are what it does, for those who prefer to do it by hand.

All commands below are for PowerShell. Make a folder for the recordings
and work in it:

  mkdir C:\lost-stories-capture
  cd C:\lost-stories-capture

Step R1: Install mitmproxy (only once)

  This installs version 12.3.1 into a folder of its own, using uv. It
  does not change anything else on your PC:

    uv venv mitmproxy-env
    uv pip install --python mitmproxy-env mitmproxy==12.3.1

  The programs are then mitmproxy-env\Scripts\mitmdump.exe and
  mitmproxy-env\Scripts\mitmweb.exe. mitmproxy is free and open source:
  https://mitmproxy.org (source: https://github.com/mitmproxy/mitmproxy).
  Its installer from https://mitmproxy.org/downloads/ works too; then the
  commands mitmdump and mitmweb work in any PowerShell window.

Step R2: Create and trust the certificate (only the first time)

  Run mitmdump once and stop it right away with Ctrl+C:

    mitmproxy-env\Scripts\mitmdump.exe

  This creates mitmproxy's own certificate in %USERPROFILE%\.mitmproxy.
  NEVER share that folder: it contains the certificate's secret key.

  The game only talks to servers it trusts, so trust the certificate for
  your Windows user only:

    Import-Certificate -FilePath "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.cer" -CertStoreLocation Cert:\CurrentUser\Root

  Windows shows a security warning and asks whether to install the
  certificate. Click Yes.

Step R3: Start the recording (as administrator)

  Open PowerShell AS ADMINISTRATOR (Start menu, type powershell,
  right-click, "Run as administrator"), go to your folder and start:

    cd C:\lost-stories-capture
    mitmproxy-env\Scripts\mitmweb.exe --mode "local:Vuplex WebView" --allow-hosts "app\.lost-stories\.net" --save-stream-file "training1.flows"

  What this means:
  - --mode "local:Vuplex WebView": record only the game's built-in
    browser (the game's menus are a web page inside the game). Nothing
    else on your PC is touched and no proxy settings change.
  - --allow-hosts "app\.lost-stories\.net": look only inside the traffic
    of the game's server. Everything else passes through.
  - --save-stream-file "training1.flows": the file the recording goes
    into. Name each recording for what you do, for example tutorial.flows.

  A browser tab opens with mitmweb's view; you can watch the requests
  appear, but you do not have to.

Step R4: Play

  Start the game AFTER mitmweb is running, and
  do what is asked below. Take it slowly: every step once, in a clear
  order. Write down what you did, in order (for example "started room 1
  for 1 hour, finished early, collected"). A screenshot before and after
  of anything with numbers (levels, items) helps to check the data.

Step R5: Stop the recording

  Close the game. Then press Ctrl+C in the administrator window. The
  .flows file is now complete.

Step R6: Clean and pack the recording

  In the normal window, in the folder with this program (not the
  administrator window), run:

    uv run collect_game_data.py --captures "C:\lost-stories-capture"

  This reads your .flows files on your PC only (it sends nothing; mitmproxy
  is not needed for it) and packs them, together with any other game data
  you have and we lack, into lost-stories-data\send-me.zip. Add
  --no-files --no-cache to pack only the recordings.

  What it removes:
  - all headers (they hold your login ID, session and tokens);
  - chat, login, account and password changes, SNS links, payments and
    device reports;
  - every person's IDs, and the names and comments of you, your friends,
    guild members and players in rankings (replaced by MASKED);
  - anything that still holds your own name or IDs, as a last check
    (counted in report.txt);
  - pictures, scripts and other static files (we have those).

  Please look through it before you send it: open a few files in the zip
  (Notepad works) and search for your player name and ID. If anything
  personal is still in there, do not send it; tell the maintainer.

Step R7: Remove the certificate (do not skip this)

  In an administrator PowerShell:

    certutil -user -delstore Root mitmproxy

  Windows asks you to confirm the deletion: click Yes. Check that it is
  gone (this must print nothing):

    Get-ChildItem Cert:\CurrentUser\Root | Where-Object Subject -match 'mitmproxy'

  If you want to record again later, repeat step R2's Import-Certificate
  command (the certificate files stay in %USERPROFILE%\.mitmproxy) and
  remove it again afterwards.

Step R8: Send the result

  Upload send-me.zip and send the link as in step 5, with your notes from
  step R4. Do NOT send the .flows file or anything from %USERPROFILE%\.mitmproxy. You can
  delete the .flows file afterwards, or keep it private.

What helps most right now (2026-11-30): what happens when you DO something,
not when you only open a screen.
- Battles, as many different quests as you can (checked 2026-11-30).
  Only a few quests have their battle data so far (two of the main story,
  three events and all daily quests); every other quest is refused by
  the server until someone records it. You do NOT have to play or win:
  the whole battle (waves, enemies, drops) is in the answer to the
  battle's start, which arrives before the fight begins. So for each
  quest: open it, start the battle, wait until the battle screen has
  appeared, then retire. Retiring works (the game sends a normal "retire"
  and the server answers with almost nothing) and should cost no
  stamina. Repeat that for as many quests as you can open: main story,
  events, side stories, everything. Quests you have not cleared yet work
  too.
  Two extras are welcome, but only on top of that:
  - Skip a battle you have already cleared (with a skip ticket), the
    same quest several times if you like. A skip rolls the drops without
    a battle, so many skips show the drop chances. A skip gives no quest
    data, so it does not replace entering and retiring.
  - Fully play and win a few battles, above all the first clear of a
    quest or of a quest type we lack. Only the end of a battle shows what
    the server pays for a win and which drops you collected.
  In your notes (step R4) say which battle you retired, skipped or won.
- Other actions: levelling up or limit-breaking a pilot or KMF, shop
  purchases, sending out and collecting an expedition, collecting mission
  rewards, an arena battle.
- Gacha pulls the maintainer has not seen: a pick-up or step-up banner
  (also its details popup, 詳細), a new pilot of a character you do not
  own yet, a single pull, a pull with paid currency or a ticket, and an
  exchange with gacha points.
- The gacha exchange and receiving one present from the present box.
- Training collects with a room bonus of 1 or more.
- A brand-new account's tutorial from the very first start (needs a new
  account): the biggest gap, we have never seen what the server sends
  a new player.
- Anything else you do anyway, including ordinary training collects and
  many skips of the same quest: random results (drops, training) need
  many samples.


IF SOMETHING GOES WRONG
-----------------------

(Messages of setup.ps1 are explained at the end of "THE EASY WAY".)

"'uv' is not recognized as an internal or external command"
  uv is not installed yet, or the window was opened before it was. Do
  step 1, then close the black window and open a new one (step 4).

"Game files skipped: the game folder was not found"
  Add your game folder with --game, see OPTIONS. It is the folder that holds ロススト.exe.

"Web cache skipped: no cache found"
  The game has not been played on this PC yet, or under another Windows
  user. Play it once, close it, and run the program again.

"Web cache skipped: the package brotli is missing"
  You started the program with "python" instead of "uv run". Use the line
  from step 4c.

While recording, the game shows connection errors
  The certificate is not trusted: repeat step R2's Import-Certificate
  command. If it still fails, stop the recording (Ctrl+C); the game works
  normally again without it.

mitmweb shows no requests
  Check that PowerShell runs as administrator and that the game was
  started AFTER mitmweb.

"mitmweb.exe is not recognized"
  Use the full path as in step R3 and run it from the folder where you
  did step R1.

"Recordings skipped: no .flows file in ..."
  The folder given to --captures has no .flows file. Check the path.

certutil says the certificate was not found
  It is already removed; check with the Get-ChildItem line in step R7.

The window closes immediately or something else goes wrong
  Copy the text from the black window (select it with the mouse, then
  press Enter) and send it to the maintainer.


WITHOUT UV
----------

If you already have Python 3.12, you can skip uv:

  python -m pip install brotli==1.2.1
  python collect_game_data.py


AFTERWARDS
----------

You can delete the folder C:\lost-stories when the maintainer has your
file. uv keeps its downloads in its own cache; "uv cache clean" removes
them, and "winget uninstall astral-sh.uv" removes uv itself.

If you used setup.ps1: this removes what it installed (it asks for
each item; see "THE EASY WAY"):
  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Uninstall

If you made recordings: make sure mitmproxy's certificate is removed (step
R7, or with the script:
  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -RemoveCertificate
Then delete the folder C:\lost-stories-capture (it holds the private
.flows files) and, if you do
not want to record again, the mitmproxy-env folder inside it and
%USERPROFILE%\.mitmproxy (it holds the certificate's secret key).
setup.ps1 -Uninstall never deletes your recordings: that is up to you.

SAVING WHAT YOUR ACCOUNT HOLDS (PRIVATE, NEVER SEND IT)
-------------------------------------------------------

Menu choice 2 in setup.ps1. If your game has not been updated to the final
(memorial) version, it still holds a copy of what the server last told it
about your account. This saves that copy before it is gone. Do not start
the DMM Game Player or the game before you have run it: they may update the
game. It contacts no server and changes nothing in the game.

  uv run collect_game_data.py --save-account "E:\my-account"

It writes into that folder:

  account-contents-<date>.md     what your account holds, in words: pilots,
                                 Knightmare frames, items and sakuradite,
                                 costumes, unlocked music, your scout
                                 history (with the cards of every roll whose
                                 Results you opened), the item box, progress
  account-snapshot-<date>.json   the same as data
  my-private-data-<date>.zip     your login and the game's registry key, as
                                 in "BACKING UP YOUR OWN DATA" below
  SHA256.txt                     checksums of the three files

It can only save what the game kept: the screens you opened, as they were the
last time you opened them. At the end it names the screens it found nothing
from. The item box is never in that copy; it comes only from a recording
(add --captures "<folder with .flows files>"). Guild pages are left out on
purpose: they are mostly other players' data. --with-logs adds the game's
logs to the zip. With --cache "<folder>" it reads another copy instead of
your game's (for example the Vuplex.WebView\chromium-cache\Cache folder from
an unpacked my-private-data zip); the zip is left out then, because it would
hold this PC's data, not that copy's.

Everything it writes holds your player name, ids and login: keep it, never
send it to anyone. It refuses a folder that holds a send-me.zip.

MAKING A BACKUP OF YOUR GAME
----------------------------

Menu choice 3 in setup.ps1. The script can also pack your own game into one
backup you can keep or hand on. It needs 7-Zip (the command 7z; setup.ps1
also finds it in its usual folder) and about 26 GB free where you put it.
Close the game first.

  uv run collect_game_data.py --backup "E:\backup"

It finds the game (or add --game "D:\Games\codegeass"),
packs only game content (never your web view data, logs or account), in parts
of 4 GiB named codegeass-complete-<date>.7z.001, .002, ..., tests them and
writes codegeass-complete-<date>.sha256. Keep all parts and that file together.
It changes nothing in your game folders.

BACKING UP YOUR OWN DATA (PRIVATE, NEVER SEND IT)
------------------------------------------------

Menu choice 4 in setup.ps1 (choice 2 makes this zip as well).
The game backup above holds no personal data. To keep your own data safe too
(your account's session and key), use a second command. It writes a SEPARATE
zip that the collector never uses and that you must never send to anyone:

  uv run collect_game_data.py --backup-personal "E:\backup"

The zip my-private-data-<date>.zip holds the game's web view profile (cookies
and session), the game's registry key (your saved account link; exported with
the Windows command reg export) and a README-PRIVATE.txt. Add --with-logs to
include the game's logs and crash reports as well. It refuses a folder that
holds a send-me.zip, so the two cannot end up side by side by accident. Close
the game first.

To put it back (it never overwrites: if the web view folders or the registry
key exist already, it stops before doing anything):

  uv run collect_game_data.py --restore-personal "E:\backup\my-private-data-<date>.zip"

When you are done, send only send-me.zip.

RESTORING THE COMPLETE BACKUP
-----------------------------

Menu choice 5 in setup.ps1 (it also restores a my-private-data zip).
If you got the complete game backup (codegeass-complete-*.7z.001, .002, ...
with a .sha256 file; all parts in ONE folder), this script can unpack it.
It needs 7-Zip (the command 7z) and about 30 GB free on the drive that holds
your AppData folder. Close the game first.

  uv run collect_game_data.py --restore "<folder>\codegeass-complete-2026-12-05.7z.001" --game "D:\Games\codegeass"

--game is the NEW folder for the installed game. The script checks every part
against the .sha256 file, unpacks, and then puts the three folders in their
places (the game, and AppData\LocalLow\dmm\ロススト and
AppData\LocalLow\Unity\dmm_ロススト). It never overwrites: if one of the
three folders exists already, it stops before doing anything, so rename or
move the old ones first.

Afterwards start the game only
through the offline server's launcher.
