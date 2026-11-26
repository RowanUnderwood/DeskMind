# Tests on the real Tandy 1000 TL/3

## Round 12: DeskMind 0.12.0 - Create > Random, Pictures > Auto generation, clean Shut down all

**New:** a **Random** button on the Create screen (replaces View; click the picture to view it); **Pictures > Auto
generation** (N random pictures as a live slideshow); MindServer's **Shut down all** and `STOP-MINDSERVER.bat` close the
service windows left at "Press any key". DeskMind now uses two mTCP sockets: leaving a picture job (Esc) no longer waits
for the picture to finish.
**First on the PC:** close MindServer and run START-MINDSERVER.bat (latentexplore must be running).
Checked in 86Box SL/2 (`vm\shots\auto1_*`, `auto3_*`) against a private MindServer with the real latentexplore and
ComfyUI: Random (prompt in the lower box, picture full screen), Auto generation of 3 to the end (transitions, "next: n%"
strip), Esc in the first-picture box and mid-show (MindServer log: cancel within a second, ComfyUI interrupted). Not
checked there: memory on the TL/3, real WiFi timing, the mouse (the VM ran without one).

1. **W boot**, `DESKMIND`, DeskMind > **About**: note the free memory (0.11.0 showed 127K; about 4K less expected).
2. **F3 Create > Random.** "Inventing a random picture...", the invented prompt in the lower box, then the picture
   full screen. Back on Create: click the thumbnail on the right: does it open the picture? Then **Again**: the same
   prompt, a different picture?
3. **Pictures > Auto generation**, 3. Progress box for the first, then full screen; each picture stays at least the
   slideshow delay, switches with an effect, and the next appears without you doing anything. When the next isn't ready,
   the strip at the bottom says "next: n%". After the third: back to the Gallery with all three in it.
4. Auto generation again, 5, and press **Esc** while a picture is being drawn: it should stop at once ("stopped with
   Esc"). On the PC, the log in the Services tab shows "job N cancelled". About: free memory back to step 1's value?
5. A quick Chat message and a Gallery Sync afterwards (the network change): both fine?
6. **On the PC**, at the end of the day: Services > **Shut down all**. All service windows (NInfer, ComfyUI, music
   worker) should close by themselves, and your other consoles stay. Or STOP-MINDSERVER.bat: same.

## Round 11: DeskMind 0.11.0 - Help (F1), Sync from server with deletes, random pictures

**New:** F1 Help (pages Start, Chat, Pictures, Music, Settings from `C:\DESKMIND\HELP.TXT`); Chat menu > Sync from
server; Pictures and Music Sync now also delete what was deleted on MindServer (after asking) and offer to upload or
delete what is only on the Tandy; chat "random picture" via latentexplore; MindServer's new Chats tab.
**First on the PC:** close MindServer and run START-MINDSERVER.bat (it also starts latentexplore now and leaves
running services alone). Checked in 86Box SL/2 (`vm\shots\sync1_*`, `sync2_*`): Help pages and scrolling; all three
syncs against a seeded test server (download, upload, delete, renamed chat, bundled song kept); a second sync
changed nothing. Not checked there: memory on the TL/3, real WiFi timing.

1. **W boot**, `DESKMIND`, DeskMind menu > **About**: note the free memory. Press **F1** on the Chat screen (Chat
   page), PgDn/scroll bar, click each page button, Close. About again: same free memory as before Help?
2. F1 from the Gallery (Pictures page) and the Music screen (Music page). Esc closes Help.
3. **Pictures > Sync from server.** The first time it may say some pictures are "only on this Tandy" (pictures deleted
   on the PC before this version): choose Upload, Delete here or Leave as you like. Note the result line.
4. **Chat > Sync from server**: same idea for chats. In MindServer's **Chats** tab, rename a chat, delete another;
   sync again: renamed title in Chats, the deleted one gone (after the question)?
5. **Music > Sync**: songs deleted or replaced on the PC go (after the question); Raster Rush and LONGTEST stay.
6. Chat: "surprise me with a random picture", then "a random picture of a castle". Status "Inventing a random
   picture...", then drawing; does the second one show a castle?
7. Sync each screen a second time: it should say nothing new, nothing deleted.

## Round 10.2: 19 music styles (no Tandy changes)

**New:** blues, jazz, country, classical, waltz, techno, chiptune, rock, march, jig, ragtime, bossa, synthwave, surf,
space and puzzle join cracktro, adventure and dungeon. Only the PC changed (music worker restarted already).
**First on the PC:** close MindServer and run START-MINDSERVER.bat (it leaves NInfer and ComfyUI running).

1. **W boot**, Chat: ask for a few named genres ("a blues song", "a jig for my Irish pictures", "spy music", "a
   ragtime tune"). Does each song card name/fit the style you asked for? Play them in the Music screen.
2. Ask for something not in the list ("a polka") — Qwen should pick the closest style and say so.
3. Try two on a new-style song, Keep one, Revise its drums: the style should carry through.

## Round 10.1: DeskMind 0.10.1, network retries (round 10 step 5 problems)

**What round 10 showed:** every revise that failed on the Tandy had finished on the PC (the library has two "Meadow
Wanderings song 5" with the same parent, and Space Pictures went up to E and then F#). The WiFi lost the answer, and
retrying made a second revision.
**Fixed:** a connect now tries again every 3 s (mTCP would only resend a lost SYN after 10 s, exactly when DeskMind
gave up); revise / undo / try two / keep send their request again with the same key (MindServer gives back the same
job, no duplicate) and the wait for the result reconnects; MindServer sends a line every 5 s while a song is made.
Every network failure adds a line to **`C:\DESKMIND\NET.LOG`**, and MindServer now logs to `helper\out\mindserver.log`.
**First on the PC:** restart MindServer (STOP-MINDSERVER.bat, START-MINDSERVER.bat); the music worker can stay.

1. **W boot**, `DESKMIND`, F7. Repeat round 10 step 5 for a while (Revise key higher/lower, drums, Undo, Try two,
   Keep), with a song playing as before. You may see "No answer, asking again..." or "Connection lost, asking
   again..." in the busy box: that's the fix at work. Report any error box (its text) and whether a song ever got
   revised twice (two steps of key change for one click).
   passed with no issues.
2. Afterwards, bring back `C:\DESKMIND\NET.LOG` (or a photo of `TYPE NET.LOG`) if it exists, plus the time of any error
   box: I'll match it against `mindserver.log`.
   Could not locate any `C:\DESKMIND\NET.LOG` after exiting deskmind.
   **Expected:** NET.LOG is written only on a failure or a connect that needed more than one try. mindserver.log
   agrees: 74 Tandy requests 14:12-14:28 on consecutive client ports (a retried connect skips one) and no repeated
   request key. The network didn't drop anything this session, so the retry paths are still unexercised on the TL/3;
   if an error or "asking again..." shows up later, check NET.LOG then. Create screen also fine.

## Round 10: DeskMind 0.10.0, music v2 (long songs from disk, PC speaker, revisions)

**New:** songs over 32 KB play from the disk through a 16 KB buffer; music (and the sound effects) can play on the PC
speaker; the Music screen has Revise... / Undo / Try two / Keep, and Chat understands "two sketches", "keep B", "new
drums", "undo". Checked in DOSBox (MUSTEST, all PASS) and 86Box (a 48 KB song playing in the Music screen).
**First on the PC:** restart MindServer *and* the music worker (STOP-MINDSERVER.bat, START-MINDSERVER.bat): both have
new code. Until then the revision buttons say "MindServer refused it".

1. **Normal boot**, `CD \DMTEST`, then these four (each ends with MUSTEST PASSED; the results also go to MUSTEST.LOG):
   - `MUSTEST RASTER.T3 /S 20` (the proven path, regression)
   - `MUSTEST LONG.T3 /S 60` (48 KB, streamed: "no underruns")
   - `MUSTEST LONG.T3 /S 40 /STALL 6` (forced to run dry: "underruns: n", still PASS)
   - `MUSTEST RASTER.T3 /S 20 /SPK RASTER.SPK` (**PC speaker**: you should hear the tune on the speaker; the counts
     must match the PC's reference)
     passed:
2. `DESKMIND`, F7: **LONGTEST** (2:34) > Play. It plays from the disk: let it run into Chat, Gallery thumbnails and a
   Sync. Any audible gap? The panel says "Waited for the disk n times" if the buffer ran dry.
   passed
3. Settings (F5): tick **Use the PC speaker**, Save. Play Raster Rush: is it recognisable on the speaker? Untick, Save:
   back on the chip. Also `DESKMIND /SPEAKER` and `SLIDES /SPEAKER`.
   passed synced 9 pictures with no skipping
4. **W boot**, Chat: "two short sketches of a cracktro tune" (two cards, Sketch A plays), "keep B" (the sketches
   disappear, the full song plays), "keep the tune but different drums", "undo that". The Music screen should end
   with one song for it.
   Passed
5. Music screen: select a song > **Revise...**: untick the tune, Revise. Then **Undo**, **Try two**, and **Keep** on a
   sketch. Report anything odd in the dialog or the list.
   
    Revise with key "higher" got "connection reset" (intermitant)
    Sometimes we get "no answer from 192.168.2.192:8286" error.  (retry and it works)
    On revise key up on space pictures we got "the server stopped answering" once.
    
   
6. Chat: "an epic cracktro for my slideshow" (about 5 minutes, ~100 KB, played from disk).
passed

## Round 9.2: DeskMind 0.9.2, dialogs give their memory back

**Your round 9.1 finding:** Help > About went from 145K to 69K just by opening Settings. Each dialog saves the screen
under it (Settings: 41K). That came from the C heap, which took about 76K from DOS for it and kept it. Now every
save-under is its own DOS block, handed back when the dialog closes (the heap is only the fallback).

1. **W boot**, cold start, Help > About: note the free memory (was 145K).
2. Settings (F5), Cancel, About again: **about the same** as step 1 (was 69K).
3. Chat with a drawing, a Gallery slideshow, a song: About after each. Drops now come from what the screens keep
   (chat text, thumbnails), not from dialogs.
4. Optional: `CD \DMTEST`, `SAVETEST`: every line PASS (20 rounds of the Settings + message box save-unders, free DOS
   memory identical after each).

## Round 9.1: DeskMind 0.9.1, slideshow memory fix

**Your round 9 test 3** ("Music: random songs" in Settings, then a slideshow: "Not enough memory for the slideshow").
Cause: a 16-bit overflow made the slideshow ask EMS for **0 pages** (64000 + 16383 > 65535), so since 0.8.4 every
slideshow quietly used a 63K DOS block, and About's "slideshow in EMS" only counted free pages. With the song's ~25K
taken first, 63K no longer fitted. Now the picture buffer really is in EMS, the music starts only after the buffer
has its memory, and a failure says why (e.g. "EMS error 80h, 41K free of 63K").

1. Help > About: it should say **"slideshow in EMS"** (now a real allocate-and-map test). If it says "EMS error XXh",
   write down XX.
2. `C:\DESKMIND\SLIDES /LIST`: the last line should be **"Picture buffer: in EMS."**
3. Repeat round 9 test 3: Settings > Music: random songs > Save, then F6. Music and pictures, no error.
   Also with a long chat open, and after Settings a few times.
4. About after the slideshow: the free memory should no longer drop by the slideshow (it was the 63K DOS block's
   heap side effects before; now nothing comes from DOS).
5. Then continue round 9 from test 4.

## Round 9: DeskMind 0.9.0, music (songs, jukebox, slideshow music, modem start-up)

**New:** songs for the Tandy's sound chip (3 voices + noise drums), played in the background from the timer
interrupt at 120 Hz, a Music screen (F7), slideshow music, songs made in Chat, and a modem handshake at start-up
when MindServer answers. Raster Rush (the drum version you checked with RASTER.COM) is the first song.
Checked in 86Box and DOSBox only: every chip write on its tick, BIOS clock right, IRQ0 restored.  **Not heard yet.**

1. **Normal boot**, `DESKMIND`: the **old chime** (offline). **F7** Music > Raster Rush > **Play**.
   It should sound exactly like RASTER.COM did, take 1:17 (stopwatch), and the clock in the panel should count.
   A note in the menu bar while it plays; **F8** stops it.
2. While a song plays: open Chat, scroll, Gallery, view a picture, Settings, F6 slideshow (every effect).
   **No stutter, no stuck or wrong notes, no hangs.** DeskMind's own blips are quiet during music and come back after.
   **Loop** repeats it; **Random** goes on to the next song (with one song: Raster Rush again).
3. Settings (F5): **Music: random songs**, Save, then F6: music starts with the slideshow and stops with it.
   From DOS: `SLIDES /M RASTER` loops Raster Rush during the show, `SLIDES /M OFF` none.
4. After about an hour with music on and off: `TIME` at the DOS prompt should match a clock (the BIOS clock keeps going). **Skipped (2026-10-10, user): MUSTEST on the TL/3 counted 1400 BIOS ticks vs 1398 expected.**
5. **W boot** with MindServer running on the PC (START-MINDSERVER starts the music worker on the 3090 too):
   DeskMind greets you with the **56k modem handshake** (about 6 s; any key stops it).
6. Chat: **"make a fast cracktro song for the space pictures"** (or "a slow spooky dungeon tune"). A song card (note +
   title) arrives a few seconds after the reply and starts playing. Click it to stop / play again. **F7**: it is in the list.
   **Sync** in the Music screen fetches songs made in MindServer's Music tab.
7. Help > About while a song plays (W boot), and again during a slideshow with music: the free memory.
8. Optional: `CD \DMTEST`, `MUSTEST C:\DESKMIND\MUSIC\RASTER.T3` (about 80 s): all lines should say PASS, especially
   "every one on its tick" and "BIOS ticks during playback". `MUSTEST MODEM.T3` for the short one.

Report: does it sound like RASTER.COM, tempo right, any glitch during disk/network/slideshow, the modem sound, the
chat song, the memory numbers, MUSTEST's lines.

## Round 8.3: DeskMind 0.8.3, stuck sounds: the real cause

**Found (in 86Box):** the timer code that plays sounds read its settings through the wrong segment whenever the tick
interrupted DOS, the disk or the network driver. At the end of a sound it then sometimes "silenced" the PC speaker
instead of the Tandy chip, so the last note kept ringing until the next sound. The same bug made the 86Box Tandy crash
during disk writes. 0.8.3 is built so that this code can't make that mistake. Details: CLAUDE.md, 0.8.3.

1. Use DeskMind normally, W boot, for a good while: Chat (open chats, replies, drawings), Gallery (Delete, Sync),
   Picture. **No note should hang any more**, and no click should run long.
2. If one ever does: press **F9** (up to four times) while it rings. Each press says what it did on the status line and
   appends to `C:\DESKMIND\SOUND.LOG`. Note which press stopped it, and if none did, unplug the PicoMEM audio jack.
   Bring the card back (or the log).
3. Optional: `CD \DMTEST`, `SNDTEST /D /N 192.168.2.192` (your MindServer's IP): sounds with disk and network load.
   `miss` should stay 0, and nothing should stick in the LISTEN pauses. Esc writes `SNDTEST.LOG`.

## Round 8.2: DeskMind 0.8.2, stuck sounds (SNDTEST)

0.8.2 paces every write to the sound chip and rewrites all four volumes on every timer tick, so a lost write
should last 55 ms at most. `C:\DMTEST\SNDTEST.EXE` checks the cause on the real machine.

1. `CD \DMTEST`, `SNDTEST`. It plays DeskMind's sounds in random order, often cutting into each other. After every
   40 sounds the line says **LISTEN: quiet now** for 1.5 s: any tone you hear then is a stuck note.
2. Keys: **0** = old chip writes (as in 0.8.1), **1** = paced writes, **2** = paced + refresh (0.8.2, the default),
   **D** = disk load on/off, **Esc** = quit. Run each mode for about 10 rounds with D off, then again with D on.
3. Do it once after a normal boot and once after a **W** boot (WiFi).
4. Report per mode: stuck notes yes/no (and roughly how often), D on/off, normal/W boot.
5. Then use DeskMind normally for a while (Chat, replies, Delete, Picture, Sync): no note should hang.

## Round 8.1: DeskMind 0.8.1, Sync chime and both picture folders

W boot.

1. **Sync chime**: make a picture or two in `DESKMIND /CGA` (Create), exit, start `DESKMIND`, Gallery, **Sync**. The
   chime plays once the Gallery has redrawn and **stops by itself** (well under a second). Then the reverse: a picture
   made in normal mode, synced in `/CGA`. If a note still hangs, say for how long, and whether it stopped on its own.
2. **Rename both**: rename a picture that you have in both modes. The status line says "Renamed." (it used to be
   overwritten at once). The other mode shows the new title too.
3. **Delete Everywhere both**: delete that picture with Everywhere. The status line says "... here, in the CGA
   pictures and on MindServer" (or "Tandy pictures" from `/CGA`), and it's gone in the other mode as well.
   Plain **Delete** still removes only this mode's copy.

## Round 8: DeskMind 0.8, Delete Everywhere fix and CGA mode

MindServer must run the 2026-10-04 code (restart it once). W boot.

1. **Delete Everywhere with MindServer stopped**: Gallery, pick a picture, Delete, Everywhere. Within about 3 s a box
   says MindServer didn't answer and offers "Delete here" or "Cancel". Cancel keeps the picture. With MindServer
   running, Everywhere deletes it on both and Sync does not bring it back.
2. **Normal mode still the same**: `DESKMIND` looks and works as in 0.7 (16 colours).
3. **CGA mode**: `DESKMIND /CGA`. Black-and-white screen; the menus, dialogs (F5: the check marks) and pointer work.
   The Gallery is empty at first (CGA pictures live in `PICSCGA`): press **Sync**. It fetches CGA versions of every
   picture (about 17K each; MindServer makes each one the first time, so expect a minute or two).
4. **CGA pictures**: view several. Each shows in its own palette (green/red/brown, cyan/magenta/grey, cyan/red/grey,
   with a coloured background sometimes) or in 640x200 black and white, and the screen comes back to the GUI after.
   Compare with MindServer's Dither Lab (mode `cga`) for the same picture. **Report any picture whose colours differ
   from the Dither Lab**: the Tandy's CGA palettes are emulated, and the cyan/red ones (mode 5) are the most likely to differ.
5. **CGA chat and create**: ask "Which PC is this?" (Qwen should describe a 286 with CGA), ask for a drawing, and
   make one with Create. Both should look bold and simple and arrive in CGA.
6. **Slideshows**: F6 in CGA mode, and `SLIDES /CGA` from DOS. Pictures change mode and palette as they come up.
7. Exit, then `DESKMIND` again (no /CGA): the 16-colour pictures are all still there.

## Round 7: DeskMind 0.7 (Phase 7), from any prompt

1. Type `MENU`: the APPLICATIONS section lists DESKMIND and SLIDES. Type `DESKMIND` from `C:\` (W boot): it starts,
   and after Exit you are back in `C:\`. `SLIDES` works the same way, in either boot mode.
2. Slideshow in random order: the "n/16" number belongs to the picture (the newest picture is always 1/16).
3. Chat: send a few messages in an old chat, Exit, start again and reopen it. Everything is there, and long answers keep
   their paragraphs.
4. Long-chat test: a generated 120 KB chat `LONG0001.TCH` is in `C:\DESKMIND\CHATS` (installed 2026-09-30; its
   first question starts "Q0000 a draw pixel 286..."). Open it: it should
   show the newest part within about 1-2 s with "(Earlier messages are saved, but not shown ...)" at the top. Send one
   message: no pause when it saves. Delete it afterwards with the Chats dialog.
5. Gallery Sync still fetches new pictures from MindServer (the list is now read line by line).
6. `TYPE C:\DESKMIND\README.TXT | MORE`: the short guide.

## Round 6: slideshows (Phase 6), from C:\DESKMIND

No network or MindServer needed: slideshows use the pictures already on the Tandy.

1. **Timing of every transition** (normal or W boot):
   ```
   C:
   CD \DESKMIND
   SLIDES /BENCH
   ```
   It plays each transition once, then prints how long each took (also in `SLIDES.LOG`).
2. **Stand-alone slideshow**: `SLIDES` (all pictures in DeskMind's PICS folder, newest first, 8 s each, random
   transitions, looping). Keys: Space/Enter/Right = next, Left = back, P = pause, T = title strip on/off,
   E = step through the effects (the name shows in the strip), Esc or a mouse click = quit.
   Options: `SLIDES /D 5` (seconds), `SLIDES /E 6` (always dissolve), `SLIDES /R` (random order),
   `SLIDES /NOTITLE`, `SLIDES /ONCE`, `SLIDES C:\SOMEWHERE` (another folder), `SLIDES /?` (help).
3. **In DeskMind**: Gallery > **Slideshow** (starts at the selected picture), Pictures menu > Slideshow, or **F6**.
   Settings (F5) has **Effect: ...** (click to cycle; Random = a different one each time) and the seconds per picture.

What to report: the /BENCH numbers, which transitions you like or dislike, and anything that looks wrong at the end
of a transition (every one should end with exactly the picture, no leftovers).

---

## Round 5: DeskMind 0.5 (Phase 5), from C:\DESKMIND

On the PC: **restart MindServer** (close its window, `START-MINDSERVER.bat`). This version sends keep-alives while
Qwen thinks. NInfer and ComfyUI must be up (the menu bar on the Tandy shows "Qwen ok  Draw ok").
Boot the Tandy with **W**, then:

```
C:
CD \DESKMIND
DESKMIND
```

The first start creates `DESKMIND.CFG`, `PICS\` and `CHATS\` there. F2 Chat, F3 Create, F4 Gallery, F5 Settings,
F10 or Alt+letter for the menus, Esc to leave.

1. **Gallery (F4) > Sync**: pulls all pictures from MindServer. Arrows move the selection, Enter or a double-click views
   a picture, and **List** switches to the list view. Try Rename and Delete.
2. **Chat (F2)**: type "Hi! What computer am I on?" and press Enter. You should see a thinking spinner in the status bar,
   then the reply appearing a few words at a time, with a blip.
   Then "Can you draw me a castle on a hill?": after a short reply, the status bar shows "Drawing... %", then the picture
   appears in the chat as a thumbnail. Click it (or scroll to it) to view it full screen.
3. **Ask about a picture**: Gallery > pick one > **Ask Qwen**. Chat opens with the picture attached; ask "What is in
   this picture?".
4. **Chats** button: the saved chats (`CHATS\*.TCH`). Open an older one, delete one, start a New one.
5. **Create (F3)**: type an idea, then Create. Qwen improves it and shows it for editing (OK), then a progress bar
   counts the drawing steps, and the picture shows full screen. **Again** makes another with the same prompt.
   **Enhance rules** lets you edit how Qwen rewrites prompts (it is saved on MindServer).
6. **Settings (F5)**: sound on/off and the other options. Settings are kept in DESKMIND.CFG.

What to report: anything slow, wrong or ugly, and how long a chat reply and a picture take on the Tandy.

---

## Round 4: GUITEST (Phase 4 base libraries), from C:\DMTEST

MindServer must be running on the PC (`START-MINDSERVER.bat`). Boot the Tandy with **W**, then:

```
C:
CD \DMTEST
GUITEST
```

1. It says "Starting the network...", then shows the DeskMate-style screen: a menu bar (File, Test, Help), a
   "Pictures" window (empty the first time), and a status bar.
2. **Sync** (button, or File > Sync from server): a "please wait" box counts the downloads. Then 6 pictures appear in
   the list. The first run creates `C:\DMTEST\PICS` and `C:\DMTEST\DESKMIND.CFG`.
3. With the mouse: click list entries (the thumbnail on the right follows), double-click one to view it full
   screen, and click or press a key to come back. The status bar shows how long loading took.
4. Try **Rename** (type a new title, OK), **Prompt** (shows the prompt the picture was made from), the **Test** menu
   (memo editor, input box, message box), and **Help > About** (shows free memory and EMS).
5. Keyboard: F10 or Alt+F / Alt+T / Alt+H open menus; arrows move; Tab moves between controls; Esc closes.
6. **File > Exit** (or Esc, Yes) takes you back to DOS.

Also run `V640` once more: screen 3's "8x8 character" time should be much lower than the 560 us from round 3
(new table-driven text).

What to report: anything that looks wrong or slow, whether the mouse cursor ever leaves marks behind, and whether
Sync worked. `DESKMIND.CFG` holds the server address if you ever need to change it.

---

# Phase 0: feasibility tests

## Round 3: run from the hard disk (C:\DMTEST)

Round 2 results: V640 and all NETTEST checks work on the real TL/3. Two bugs were left, both fixed in this build:
- The garbage rows at the top of the screen came from V640's log lines being echoed to the console while in graphics mode.
  Log lines now go to the file only while graphics are on.
- NETTEST froze on exit. It now prints `Stopping mTCP...`, `mTCP stopped. Closing the log...` and `Done.`, so the last line shows
  where it stops. Running from C: tells us whether E: (PMDFS) was involved.

Boot with **W**, then:

```
C:
CD \DMTEST
V640
NETTEST 192.168.2.192
```

Check: no garbage rows on any V640 screen (click all the sound buttons a few times), a clean exit, and NETTEST reaching `Done.`
The logs `V640.LOG` / `NETTEST.LOG` are written to `C:\DMTEST`; I'll read them from the image when the card is back.

---

## Round 2 (after the first run on 2026-09-29)

Round 1 findings:
- V640 refused to start graphics. With DOS=UMB, MS-DOS keeps a small block (the UMB link) at the very top of
  conventional memory, inside the 640x200 video RAM, so the memory claim didn't land exactly on 9000h. V640 now keeps that block
  safe during graphics mode, and it writes the whole memory chain to `V640.LOG`.
- NETTEST stopped right after its title line, inside the mTCP startup. It now prints each step
  (`reading mTCP settings...`, `starting the TCP/IP stack...`), so we can see which one hangs.

What to run (boot with **W**):

```
E:
CD \DMTEST
V640
NETTEST 192.168.2.192
```

If NETTEST hangs again, note the last line it printed. Then reboot with W and try once more with mTCP tracing on:

```
SET DEBUGGING=127
SET LOGFILE=C:\NETTRACE.TXT
E:
CD \DMTEST
NETTEST 192.168.2.192
```

Also try running it from C: instead of E: (copy first: `MD C:\DMTEST` then `COPY E:\DMTEST\*.* C:\DMTEST`).
Then bring the card back: `V640.LOG`, `NETTEST.LOG` and `C:\NETTRACE.TXT` (inside the C: image) tell me the rest.

---

## Round 1 instructions

Four things to prove on the real machine before building DeskMind on top of them.
The test files are in `D:\DMTEST\` on the SD card, which the Tandy sees as **`E:\DMTEST`** (PMDFS).
Each program writes a log (`V640.LOG`, `NETTEST.LOG`) into the folder it runs from. Bring the card back
to the PC afterwards, or just tell me what you saw.

## On this PC first

1. **Once:** run `setup-firewall.bat` (it asks for admin). It opens TCP 8286 to your local network only.
2. Run `START-MINDSERVER.bat server`. A console window opens with `MindServer 0.1 listening on 0.0.0.0:8286`.
   Leave it open. (ComfyUI and NInfer aren't needed for these tests.)

## Test 1: 640x200x16 video, mouse, sound (normal boot is fine)

```
E:
CD \DMTEST
V640
```

1. Text screen: check that it says **Tandy 1000 SL/TL/RL (Video II)** and **Reserve video memory: ok (segment 9000)**. Press a key.
2. You'll hear a short rising chime (Tandy 3-voice sound) and see **screen 1**: 16 colour bars numbered 0-15, a striped
   line pattern (left: thin coloured lines on every other row; right: 1-pixel vertical stripes), dither swatches and the
   character set. Things to look for:
   - Is **colour 6 brown or dark yellow** on your monitor?
   - Do the lines look like evenly spaced thin lines, and **not** four wide bands? (Wide bands would mean a different memory layout.)
3. Press **2**: the dithered Might and Magic picture (from `TEST640.RAW`). It should fill the screen at the right shape.
4. Press **3**: speed numbers (full-screen copy, clear, time per character).
5. Press **4**: mouse and sound. Move the mouse; you should see a white arrow and changing x/y. Click **Startup / Reply /
   Image / Error** to hear each effect (or press S R I E). **Sound** toggles sound off and on.
6. Press **5**: three transitions (wipe, blinds, dissolve) with their times at the bottom.
7. Press **Esc** (or Q). You should be back at a normal DOS prompt with a clean 80-column text screen.

If the picture is garbage or the machine hangs at step 2, try `V640 /320` (the 320x200x16 fallback) and tell me.

## Test 2: network (boot with **W**)

Reboot and press **W** at the "Normal or WiFi network" prompt. Then:

```
E:
CD \DMTEST
NETTEST 192.168.2.192
```

It runs five tests and ends with **ALL TESTS PASSED**. Key numbers are the download speed (bytes/s) and whether the
streamed lines arrive a few words at a time. It also overwrites `TEST640.RAW` / `TEST320.RAW` with fresh copies.
(A line "End: heap is corrupted!" at the very end is a known false alarm from the compiler's runtime; ignore it.)

Then run `V640` again in W mode. That checks the video memory claim still works with the network drivers loaded.

## Test 3: ComfyUI (on this PC, whenever the 4090 is free)

1. Start ComfyUI: `START-MINDSERVER.bat noqwen` (or `run_comfy_image.bat`).
2. `helper\.venv\Scripts\python helper\comfytest.py`
3. It generates one 1024x768 Krea2 image with the trimmed workflow (no SeedVR2), prints the time, and writes a
   dither comparison sheet to `helper\out\dithertest_comfy_<seed>.png`.

## What to report back

- Test 1: colour 6 brown/yellow, lines OK?, the numbers from screens 3 and 5, mouse OK?, sound OK?, clean exit?
- Test 2: PASSED or not, the download speed.
- Or just bring the SD card back: the logs are in `D:\DMTEST\`.
