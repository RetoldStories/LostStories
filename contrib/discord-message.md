**Contributor script: please read `README.txt` first**

The package has a guided script, `setup.ps1`. Read the README before you run it: it explains every step, option and message.

**What it does**
The script checks your game for data I don't have yet and puts only that into one file, `send-me.zip`, together with a short report in plain words so you can see what's inside. If you don't have the small helper tool it needs (*uv*), it offers to install it first. Before every step it tells you what it is about to do and asks if that's okay, so nothing happens behind your back.

Optionally, it can also record what the game and its server say to each other while you play (`-Record`). That is the only part that takes more effort: it needs administrator rights and a temporary security certificate, which you have to remove again afterwards. The README explains this in detail, and the script offers to do the removal for you.

**What it does NOT do**
- Send anything anywhere. You decide whether to send `send-me.zip`.
- Change, move or delete anything in your game folders.
- Put account data into `send-me.zip` (name, ID, friends, guild, progress, items, purchases, login, cookies). Only menu choices 2 and 4 read your own data, on purpose, into private files that stay on your PC.
- Delete your recordings.

**Run it**
1. Close the game and unzip the package to a simple folder, for example `C:\lost-stories` (not inside the game folder).
2. Open PowerShell in that folder: open the folder in Explorer, click into the address bar at the top (where the path is shown), type `powershell` and press Enter. A blue window opens, already in that folder.
3. Copy this line into the window (right-click pastes) and press Enter:
```
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
(`-ExecutionPolicy Bypass` because the script isn't signed; this run only.) It shows a menu: **1** collects the data for me. Add `-WhatIf` for a dry run, `powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Uninstall` to undo.

**Game not updated yet? Save your account first.** Menu choice **2** saves what your account holds (pilots, frames, items, scout history ...) from the copy your game still has on your PC, into a folder of your choice. That folder is **private**: never send it to anyone, not even to me. Don't start the DMM Game Player or the game before running it, or it may update. The menu also backs up the game itself (**3**), backs up your login (**4**) and restores either (**5**).

Look through `send-me.zip` before sending. Upload it to a file hoster of your choice (MEGA, MediaFire, ...) and send me the link, not the file. **Never send a `.flows` file.** First version: if something breaks, send me the text from the window.
