# DeskMind + MindServer

![A Krea 2 picture ("Dungeon Wraiths" box art) dithered by MindServer to the Tandy's 16 colours at 640x200, shown at the real 4:3 screen shape](docs/dungeon-wraiths.png)

*A Krea 2 picture as DeskMind shows it: dithered to 16 colours at 640x200, stretched here to the 4:3 shape of the Tandy's screen.*

AI chat and AI pictures on a **Tandy 1000 TL/3** (10 MHz 286, 640K, Tandy Video II), in 640x200 with 16 colours.

- **DeskMind** (`C:\DESKMIND\DESKMIND.EXE` on the Tandy) is a DeskMate-style DOS program. You chat with the Qwen AI,
  have it draw pictures, keep a gallery, and play slideshows. It talks over the PicoMEM WiFi to MindServer.
- **MindServer** (`helper\` on this PC) does the heavy work. It runs Qwen (NInfer on the RTX 5090) for chat, prompt
  improvement and looking at pictures, and Krea 2 (ComfyUI on the RTX 4090) for drawing. It dithers each picture to the
  Tandy's 16 colours and sends it over ready to show.
- **SLIDES** (`C:\DESKMIND\SLIDES.EXE`) is a stand-alone slideshow. It needs no network and works in any boot mode.

```
Tandy (boot W) --WiFi, HTTP port 8286--> MindServer (this PC)
                                            |-> NInfer / Qwen    127.0.0.1:1234  (RTX 5090)
                                            '-> ComfyUI / Krea 2 127.0.0.1:8188  (RTX 4090)
```

---

## On the PC: MindServer

### First time only

1. The Python environment is `helper\.venv`. If it's missing, `START-MINDSERVER.bat` prints the two commands that create it.
1. For web search in chat: install Node.js (20.18 or newer), then in `helper\mcp` run `npm ci` (it installs the pinned
   `mcp-web-search-tool` from `package-lock.json`). Without it, chat works but can't search.
2. Run **`setup-firewall.bat`** once. It asks for administrator rights and opens TCP port 8286 to the local network only.

### Every time

| Command | What it starts |
|---|---|
| `START-MINDSERVER.bat` | NInfer (Qwen), ComfyUI (Krea 2), the music worker (MIDI-GPT), latentexplore and MindServer, each in its own window |
| `START-MINDSERVER.bat noqwen` | ComfyUI, the music worker and MindServer. Pictures and songs work, chat doesn't |
| `START-MINDSERVER.bat server` | MindServer only (Dither Lab, tests) |
| `STOP-MINDSERVER.bat` | Stops them all and closes their windows (the ones left at "Press any key"; the latentexplore window too) |

A service that already answers is not started twice.

**Which Qwen:** the Services tab's "Qwen model for Start" picks the model NInfer loads: `thinkingcap` (the default, the
ThinkingCap-Qwen3.8-27B fine-tune) or `full` (the published NVFP4 build). Both answer as `qwen3.8-27b`. The choice only applies
when MindServer or `START-MINDSERVER.bat` starts NInfer; a NInfer that is already running (maybe started by another app) keeps
its model, and MindServer warns in its log and console. Stop and start NInfer to switch.

**NInfer needs about 29 GB free on GPU 0 for thinkingcap** (25 GB for full), so start it right after a clean boot, before browsers
or games. It then runs with a 65,536-token context, far more than DeskMind needs. If Qwen isn't running, DeskMind says so and
names this PC's address. Create can still draw your prompt as typed, without Qwen.

**The music worker** (`Labtext2midi\launch-music-worker.bat`, http://127.0.0.1:8287) runs MIDI-GPT on the **RTX 3090**
(chosen by its UUID) in the Labtext2midi Python environment. The model loads in about a second; a song takes 3 to 6 seconds.
Without it, DeskMind still plays the songs it has, but nothing new can be composed.

**latentexplore** (`H:\latentexplore\launch-desktop.bat`, the "Random AI Prompt Local" desktop app, API on
http://127.0.0.1:4173) invents the prompts for chat's random pictures: its Random generator with the Krea 2 context, then its
Auto-fix through the same NInfer. MindServer draws the result with its own ComfyUI, so latentexplore's own ComfyUI helpers
(ports 8190/8191) are not needed, and it never starts them. If port 4173 was taken when it started, it picks another port
(shown in its Providers tab); set `latent.url` in `helper\settings.json` to match, or the Services light stays red.
Stopping it in MindServer closes its window.

### The MindServer window

| Tab | What it's for |
|---|---|
| **Services** | Status lights for NInfer, ComfyUI, the music worker, latentexplore and MindServer, start/stop buttons, the Qwen model choice and the model running now, the log, and which Tandy is connected. **Shut down all** stops every service, closes their console windows (found by their launcher `.bat`, so your own consoles stay) and then MindServer |
| **Generation** | Workflow dropdown (any ComfyUI API-format workflow in `helper\workflows\`: Krea 2 Turbo, Krea 2 fine V5), its settings (steps, picture size, LoRA; remembered per workflow) and a test generation. The chosen workflow is used for everything, including Create and chat drawings on the Tandy |
| **Dither Lab** | Try dithering settings on any picture: the original beside the Tandy version at the right shape, plus a pixel zoom. Save the settings as the default |
| **Gallery** | The pictures MindServer holds |
| **Chats** | The saved chats: search titles and messages, read a chat with its pictures (click one to open it in the Gallery), rename, delete, export as Markdown. A rename reaches the Tandy on its next Chat > Sync; a delete makes that sync delete the Tandy's copy |
| **Music** | The songs MindServer holds: play the preview (made from the exact register stream the Tandy plays), rename, delete, and compose one from a description |
| **AI** | Qwen settings (including tool calls and web search on/off) and the instruction texts in `helper\prompts\*.txt`: chat, the tool/search/music parts added to it, prompt improvement and picture questions |
| **Tandy** | Port, optional token, and the 16-colour palette |

Pictures are kept in `helper\data\images\` (the original PNG plus the Tandy files), chats in `helper\data\chats\` and
songs in `helper\data\music\` (`<id>.t3` for the Tandy, `.mid`, a `.wav` preview and `.json` with the request and settings).

---

## On the Tandy: DeskMind

**Boot with W** (the PicoMEM WiFi boot), then type **`DESKMIND`** at any prompt. `C:\PLAY\DESKMIND.BAT` goes to `C:\DESKMIND`
and starts it. Without WiFi, DeskMind starts offline: the Gallery, slideshow and Music work, Chat and Create don't.

**Start-up sound:** when MindServer answers, DeskMind greets you with a 6-second 56k modem handshake (dial tone, digits,
ring, answer tone, the "bong" and the hiss) on the Tandy's sound chip; any key or click stops it, and DeskMind is usable
at once. Offline, or when MindServer doesn't answer, it plays the old chime. Sound effects off (Settings) mutes both.

The first time, open **Settings (F5)** and check the MindServer address (this PC's LAN IP, e.g. `192.168.2.192`) and port `8286`.

Options: `DESKMIND /NONET` (start offline), `DESKMIND /NOMOUSE` (keyboard only), `DESKMIND /CGA` (CGA mode, below),
`DESKMIND /NOEMS` (keep the slideshow's picture buffer out of EMS).

### CGA mode (for a plain 286 with CGA)

DeskMind also runs on PCs without Tandy video: on any PC without Tandy 1000 SL/TL/RL video it starts in CGA mode by
itself, and on the Tandy `DESKMIND /CGA` (or `SLIDES /CGA`) tries it out.

- **Screen:** 640x200 in black and white, the same layout as on the Tandy (title bars and selections are inverted, the
  desktop is a grey checkerboard). Characters 128-255 (accents, bullets, box lines) come from DeskMind's own font when
  the PC's BIOS has none.
- **Pictures:** MindServer makes a CGA version of each picture and picks, per picture, what reproduces it best: 320x200
  in 4 colours (one of the six CGA palettes, including the mode-5 cyan/red ones, plus any of the 16 background colours)
  or 640x200 in black and white. The screen switches to that mode and palette while the picture shows. Thumbnails are
  black and white. Dither Lab (mode `cga`) shows the choice and lets you force a palette or background.
- **Separate pictures:** CGA pictures live in `C:\DESKMIND\PICSCGA` (setting `pics_cga`); the Tandy pictures in `PICS`
  are untouched. Sync fetches CGA versions of everything on MindServer. Chats are shared: a picture from a Tandy chat
  is downloaded in its CGA version when you click it.
- **Qwen:** requests carry `mode=cga`, so Qwen uses `helper\prompts\*_cga.txt`: it knows it is talking to a 286 with CGA
  and asks the generator for bold silhouettes and strong contrast.
- **Sound:** the Tandy sound chip on a Tandy, the PC speaker anywhere else.

### Keys everywhere

| Key | |
|---|---|
| **F1** | Help: pages about starting, Chat, Pictures, Music and Settings (the page for the screen you are on). Also DeskMind menu > Help |
| **F2** Chat, **F3** Create, **F4** Gallery, **F5** Settings, **F6** Slideshow, **F7** Music | Switch screens |
| **F8** | Stop the music |
| **F10** or **Alt + first letter** | Menus (DeskMind, Chat, Pictures, Music) |
| **Tab / Shift+Tab** | Next or previous control |
| **Enter** | The default (outlined) button |
| **Esc** | Cancel a dialog, or stop a reply or drawing in progress |
| **Scroll bars** (mouse) | Click above or below the box to move a page (hold to keep going), or drag the box |

Everything also works with the mouse (CuteMouse must be loaded).

### Chat (F2)

- Type and press **Enter** (or Send). The reply streams in. **PgUp/PgDn**, the arrow keys and the scroll bar scroll.
- **Ask for a picture in plain words** ("draw a castle at sunset"). Qwen draws it, and the thumbnail appears in the chat.
  **Click a thumbnail** to see it full screen.
- **Ask for a random picture** ("surprise me with a random picture", "a random picture of a dragon"). latentexplore on the PC
  invents the idea (its Random generator, then Auto-fix by Qwen), keeping the subject you named, and Krea 2 draws it. Offered
  only while latentexplore runs.
- **Ask for music** ("make a fast cracktro tune for the space pictures", "a slow spooky song"). Qwen asks the composer
  on the PC for a song, and a few seconds later a **song card** (♪ title) appears and the song starts playing.
  **Click the card** to play or stop it. Songs are also in the Music screen (F7). Qwen can't hear the songs; it tells you
  what it asked for.
- **Ask about the news, the weather or anything recent** ("who won the last F1 race?", "what's the weather in Minneapolis?").
  Qwen searches the web on the PC (DuckDuckGo), reads a page if it needs to, and answers in its own words, naming the source.
  The status line says "Searching the web: ..." meanwhile. It doesn't search for things it already knows. **Privacy:** the
  search words go to DuckDuckGo. Switch search off in MindServer's AI tab.
- **Picture** attaches a gallery picture to your next message, so you can ask about it ("what's in this picture?"). Qwen sees both the
  original and the 16-colour version. It keeps the latest picture in mind for follow-up questions.
- **Chats** lists the chats saved on this Tandy (newest first) to reopen or delete. **New** starts a fresh chat.
- **Chat menu > Sync from server** makes the Tandy's chats match MindServer: chats made on the PC, longer there or renamed in
  the Chats tab are downloaded; chats longer on the Tandy are sent; chats deleted on MindServer are deleted here (it asks
  first). Chats only on the Tandy can be uploaded, deleted or left alone. Only MindServer's newest 100 chats are fetched.
- Every chat is saved as `C:\DESKMIND\CHATS\<id>.TCH` after each reply, and MindServer keeps a copy.
- **Long chats:** when a chat is nearly full, a notice says so. When it's full, Send offers **Continue**, which hides the older
  messages (they stay saved) and goes on, or **New**. A long chat always reopens at its newest part, with a note at the top.

### Create (F3)

1. Describe the picture, in any language and at any length.
2. With **Let Qwen improve my prompt** ticked, Qwen rewrites it into a prompt that dithers well (bold shapes, strong
   contrast). With **Let me edit the improved prompt** ticked, you can change the rewrite before drawing.
3. Krea 2 draws it (about 10 seconds). A progress bar shows each step, and the picture opens full screen.
4. **Again** draws the same prompt with a new seed.
5. **Random** is a surprise: latentexplore on the PC invents the whole prompt (its Random generator, then Auto-fix by
   Qwen); the text you typed is not used. The invented prompt appears in the lower box, and **Again** draws it once more.
6. Click the picture on the right to view it full screen.

**Enhance rules** (Pictures menu) edits the instructions Qwen follows when it improves prompts. They are saved on MindServer.

### Gallery (F4)

- Grid of thumbnails (6 per page) or a list with dates (**List/Grid** button). Arrows, PgUp/PgDn, Home/End or the scroll bar move. **Enter** or a
  double-click views full screen.
- **Rename** changes the title (the file keeps its 8-character ID name). **Delete** removes the picture from the Tandy only.
  **Everywhere** removes it from MindServer too. On a Tandy that also runs `/CGA`, **Everywhere** and **Rename** also change the copy in the other mode's
  folder (`PICS` or `PICSCGA`). Other PCs keep their own copies; a delete never reaches them.
- **Ask Qwen** opens Chat with the picture attached.
- **Sync** (also Pictures menu > Sync from server) makes the gallery match MindServer: it downloads the pictures MindServer
  has and the Tandy doesn't, and deletes here the ones deleted on MindServer (it asks first). Pictures only on the Tandy can
  be uploaded, deleted or left alone. MindServer records each deletion (`deleted.tomb` in its picture, chat and music
  folders); deletions from before MindServer recorded them show up as "only on the Tandy" once.
- **Slideshow** starts with the selected picture.

### Auto generation (Pictures menu)

Asks how many pictures (1-50), then makes that many random pictures, one after another (latentexplore invents each
prompt, Krea 2 draws it). The first shows a progress bar; then each picture appears full screen with the slideshow
effect (Settings) while the next one is drawn on the PC. Each stays up at least the slideshow delay. **Space** shows the
next as soon as it is ready, **P** pauses, **Esc** or a click stops: the picture being drawn is cancelled on MindServer
(ComfyUI is interrupted). All the pictures go into the Gallery. Needs latentexplore running on the PC.

### Music (F7)

Your songs, newest first, with their length and date. Music keeps playing while you chat, draw or look at pictures,
and DeskMind's own little sounds stay quiet meanwhile. **F8** stops it from anywhere; a ♪ in the menu bar shows that
something plays.

| Button | |
|---|---|
| **Play** | Play the selected song once (Enter or a double-click too) |
| **Loop** | Play it over and over |
| **Random** | Random songs, one after another |
| **Stop** | Stop the music |
| **Rename** / **Delete** | Change the title, or delete the song (**Everywhere** = on MindServer too) |
| **Sync** | Download the songs MindServer has and this Tandy doesn't, and delete here the ones deleted or replaced on MindServer (asks first). Songs only on the Tandy (like Raster Rush) stay |
| **Compose** | Go to Chat with "Compose a song:" typed in: describe it and press Enter |
| **Revise...** | A new version of the selected song. Untick the parts that should get new notes (tune, accompaniment, bass); the ticked ones stay note for note. Drums, tempo, key and length change with the buttons in the dialog |
| **Undo** | Back to the version before the last revision |
| **Try two** | Two short sketches (8 bars) in the style, key and tempo of the selected song, with new tunes |
| **Keep** | On a sketch: it becomes a full song with that tune; the other sketch goes |

**What a song is:** three square-wave voices (a lead tune, an accompaniment and a bass line) plus noise drums (hi-hats,
snare, and a short kick that borrows the bass voice for 42 ms). MIDI-GPT writes the tune and the bass over chords and
patterns from a style recipe; the accompaniment, the form (intro, themes, break, ending), the drums and the final cadence
are composed in code. Styles: **cracktro** (fast demo-scene, 140-160 BPM, minor), **adventure** (bright game
melody, 104-128 BPM, major) and **dungeon** (slow and dark, 72-96 BPM, minor); more genres are being tested (see
"New genres" below). Lengths: short (about a minute) to long (2-3 minutes), plus **extended** (about 4 minutes) and
**epic** (5-8 minutes) with a third theme and a key change. A song up to 32,000 bytes plays from memory; a longer one
plays **from the disk** through a 16 KB buffer that DeskMind tops up as it goes. If the disk can't keep up (a long
wait somewhere), the song pauses instead of playing garbage; the Music screen then says how often it waited.

**Revisions** work in Chat too: "two sketches of a jazz tune", "keep B", "keep the tune but new drums", "a new bass
line", "faster", "undo that". Every version is its own song on MindServer; on the Tandy the new one replaces the old
one (the R line in the reply), and Undo brings the old one back. Songs made before revisions can change drums, tempo
and key only.

The first song, **Raster Rush**, comes with DeskMind: the drum version that was checked on the real TL/3.

**PC speaker:** a PC without the Tandy chip plays the same songs on its speaker, and so does a Tandy with
`DESKMIND /SPEAKER` (or Settings, "Use the PC speaker"; `SLIDES /SPEAKER` for the slideshow). The speaker has one voice:
the tune plays two thirds of the time and the bass and chords take turns in the rest, about 240 times a second, so
chords come out as a fast flicker, and the drums are clicks. MindServer's `/music/<id>/wav?speaker=1` is a preview.

**New genres:** the composer has recipes for 18 more (blues, jazz, country, classical, waltz, techno, chiptune, rock,
march, reggae, jig, ragtime, bossa nova, lullaby, synthwave, surf, space, puzzle). A genre ships only after the genre
lab (`Labtext2midi\worker\genre_lab.py`: musical checks on sketches made by the real worker on the 3090) and a blind
listening quiz show it is valid and recognisably itself; until then the composer offers the three above.

### Settings (F5)

| Setting | |
|---|---|
| MindServer address / Port / Token | Where MindServer runs. Set the token only if you set one in the Tandy tab on the PC |
| Sound effects | Tandy sound: start-up chime, reply blip, "picture ready" and error sounds |
| Create: improve my prompt with Qwen | The default for the Create screen |
| Create: let me edit the improved prompt first | The default for the Create screen |
| Chat: also improve prompts of pictures Qwen draws | Better pictures, a few seconds slower |
| Slideshow seconds / Effect / random order | Used by the Gallery slideshow and by SLIDES |
| Slideshow music | **Off**, **random songs**, or **the song last played** in the Music screen (looped). Music that already plays when a slideshow starts keeps playing |

Saved in `C:\DESKMIND\DESKMIND.CFG`.

---

## Slideshows

In DeskMind: **F6**, the Gallery's **Slideshow** button, or Pictures > Slideshow. From DOS: **`SLIDES`**.

```
SLIDES [folder] [/D seconds] [/E effect] [/R] [/NOTITLE] [/ONCE] [/LIST] [/NOEMS] [/M R|OFF|song]

  folder     default: DeskMind's PICS folder
  /D n       seconds per picture (default from DeskMind's Settings, else 8)
  /E n       0 random, 1 cut, 2 wipe right, 3 wipe down, 4 blinds, 5 interlace,
             6 dissolve, 7 box out, 8 box in, 9 slide in
  /R         random order
  /NOTITLE   no title strip
  /ONCE      stop after the last picture (default: loop)
  /LIST      print the play order and exit
  /NOEMS     keep the picture buffer out of EMS (it then needs 63K of DOS memory)
  /M x       music: R = random songs, OFF = none, or a song (its name in C:\DESKMIND\MUSIC,
             or a path to a .T3 file) looped.  Default: DeskMind's "Slideshow music" setting
```

| Key | |
|---|---|
| Space, Enter, Right | Next picture |
| Left | Previous picture |
| P | Pause / go on |
| T | Title strip on / off |
| E | Try the effects one after another |
| Esc, Q, mouse click | Quit |

Pictures play oldest first, newest last, then start over (the Gallery slideshow starts at the selected picture and
goes on to newer ones). The title strip shows for 3 seconds. **"7/16" means the 7th-oldest of 16 pictures**, even in random order.

---

## Limits

Nothing crashes at these limits. DeskMind says when a list is cut short.

| What | Limit | When you reach it |
|---|---|---|
| Pictures in the Gallery | 500 | The newest 500 show, with "Showing the newest 500 of N". Sync stops when the Gallery is full |
| Pictures in SLIDES | 500 | The newest 500 play |
| Songs | 150 on the Tandy, 30,000 bytes each (1-3 minutes) | The newest 150 are listed. Sync fetches up to 40 at a time |
| Memory | Help > About shows free DOS memory, EMS, and where a slideshow would go | The slideshow's 63K picture buffer goes into EMS when there is some (the Tandy has 4 MB), so it costs no DOS memory. "slideshow needs 63K" means it won't start now |
| Pictures in the "attach a picture" list | 200 | The newest 200 are listed |
| Saved chats in the Chats list | 100 | The newest 100 are listed, with "newest 100 of N" |
| One chat on screen | about 40,000 characters, 300 messages | Notice when nearly full. Then Continue (hide the older part) or New |
| Disk | about 68 KB per picture | About 5,000 pictures fit in the free space. Long before that, the Gallery gets slow to open |
| MindServer's memory of a chat | the last 24,000 characters | Qwen forgets the start of very long chats; the transcript is still saved |

---

## Files

| On the Tandy | |
|---|---|
| `C:\DESKMIND\DESKMIND.EXE`, `SLIDES.EXE` | The programs |
| `C:\DESKMIND\DESKMIND.CFG` | Settings |
| `C:\DESKMIND\PICS\<id>.TPI` | Pictures: header, prompt, thumbnail and the full 640x200 picture in one file |
| `C:\DESKMIND\PICSCGA\<id>.TPI` | CGA pictures (CGA mode only), about 17K each |
| `C:\DESKMIND\CHATS\<id>.TCH` | Chat transcripts (plain text) |
| `C:\DESKMIND\MUSIC\<id>.T3`, `SONGS.LST` | Songs (register streams for the sound chip) and their titles |
| `C:\DESKMIND\MODEM.T3` | The online start-up sound |
| `C:\DESKMIND\README.TXT` | Short version of this guide |
| `C:\PLAY\DESKMIND.BAT`, `SLIDES.BAT` | Launchers (made by the games project's `tools\stage.py`) |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "No network ... DeskMind starts offline" | Boot with **W**. The packet driver only loads in the WiFi boot |
| "MindServer is not answering" | Start `START-MINDSERVER.bat` on the PC. Check the address in Settings, and run `setup-firewall.bat` once |
| "Qwen (NInfer) is not running on the MindServer PC" | Start NInfer after a clean boot of the PC (it needs the 5090's memory), or wait until it has loaded |
| "The music composer is ... not running on the PC" | Start the music worker (MindServer's Services tab, or `START-MINDSERVER.bat`) |
| "The slideshow could not start (...)" | The brackets say why, e.g. "EMS error 80h, 41K free of 63K". With working EMS a slideshow needs no DOS memory; without it, 63K. Start a new chat or restart DeskMind. Help > About and `SLIDES /LIST` test EMS for real |
| Colours look off | Brown (colour 6) differs between monitors. Change it in MindServer's Tandy tab. Pictures made after that use it |

---

## For developers

### Building from source

The toolchains aren't in the repository. Put them here first:

| Folder | What | From |
|---|---|---|
| `tools\ow2\` | Open Watcom v2 snapshot (extract the tarball so that `tools\ow2\binnt64\wpp.exe` exists) | github.com/open-watcom/open-watcom-v2 releases |
| `tools\mtcp\mTCP-src_2025-01-10\` | mTCP source 2025-01-10 (compiled in place, never edited) | brutman.com/mTCP |
| `tools\didder\didder.exe` | Optional dither engine for MindServer | github.com/makew0rld/didder |
| `helper\.venv\` | `py -3.13 -m venv helper\.venv`, then `helper\.venv\Scripts\pip install numpy pillow httpx websocket-client PySide6 git+https://github.com/hbldh/hitherdither` | |

MindServer writes `helper\settings.json` the first time you save a setting; it runs on built-in defaults until then.

### Working on it

- Build: `dos\build.bat` (output in `dos\out\`). MindServer tests: `helper\tests\`.
- Install on the card: `tools\card_install.ps1 -Tag <what> -Folder DESKMIND -Files ...` (dated backups, checks, compare).
- Design, protocol and history: `PLAN.md`, `CLAUDE.md`, `TESTING.md`.
- DeskMind includes mTCP, so it is **GPLv3**.

### How the 640x200x16 mode works

The TL/3 BIOS has no mode number for 640x200x16, so DeskMind and SLIDES set the video registers themselves.
Everything is in `dos\src\video.cpp`. The register values come from TANDOTS.ASM, a 1995 program written for the SL/TL/RL.

**1. Claim the memory (`vid_reserve`).** The Tandy has no separate video memory: this mode shows the top 64K of the 640K
(576K-640K, segment `9000h`). DOS holds back only the top 16K (INT 12h reports 624K), so DeskMind takes 576K-624K from DOS first:

- It saves DOS's allocation strategy and UMB link state, unlinks the UMBs and switches to **last fit** (INT 21h AX=5801h, BX=2).
  Then it allocates the block with INT 21h AH=48h, so it comes from the top of the highest free block, and puts the old settings back.
- A block that starts above `9000h` means something else holds that memory: it is freed and DeskMind stops.
- A gap between the block and DOS's top is allowed only if it holds DOS system blocks (owner 8), 1K at most. With `DOS=UMB`,
  MS-DOS keeps its one-paragraph "SC" UMB link block at `9BFFh`, inside the video memory. That gap is remembered as the "tail".
  Anything else there is refused.

If this fails, DeskMind prints why and exits before it touches the video hardware.

**2. Switch the mode on (`vid_open`).**

1. Remember the current BIOS mode (INT 10h AH=0Fh).
2. `tail_protect()` unlinks the UMBs and copies the SC block to a buffer. Pixels will overwrite that memory, and DOS must not
   walk the memory chain through it.
3. `set_640()`:
   - BIOS mode 3 first, so the BIOS data area is valid when DeskMind goes back to text.
   - Display off (`3D8h` = 13h) while the registers are loaded.
   - CRTC (`3D4h`/`3D5h`): register 9 (scan lines per row) is set to 0 **first**. With the text value still in place, the new
     row counts would briefly mean 1600+ lines, which crashed 86Box. Then registers 0-7, 0Ch/0Dh and 10h-12h.
   - Video Array (index `3DAh`, data `3DEh`): palette mask 0Fh, border 0, mode control 10h, **register 5 = 01h (the
     640x200x16 enable bit)**, register 8 = 02h.
   - `3D9h` = 0, `3DDh` = 0 (extended RAM paging off), **`3DFh` = 24h** (addressing mode; page 2, the top 64K, is displayed).
   - Clear 64K at `A000:0000`, display on (`3D8h` = 1Bh).
4. Build the line address table and load the 8x8 ROM font (INT 1Fh for characters 128-255).

**3. Draw.** The screen is a plain linear framebuffer at `A000:0000`: 320 bytes per line, two pixels per byte, **left pixel
in the high nibble**. There are no interleaved banks as in the CGA-style modes, so fills, scrolls, saving and restoring
screen areas, and full-screen copies are plain memory copies. That keeps slideshow transitions cheap, and pictures load
straight from the file into video memory. The 320x200x16 fallback is the only path that uses the BIOS: INT 10h mode 9,
with four interleaved 8K banks at `B800`.

**4. Switch it off (`vid_close`, `vid_unreserve`).** `unset_640()` reloads text-mode CRTC values, clears Video Array
register 5 and sets `3DFh` back to 3Fh, then the original BIOS mode is set again (mode 7 becomes 3). `tail_restore()`
runs **after** that, once text mode no longer uses the memory: it copies the SC block back and relinks the UMBs.
Finally the DOS block is freed.

Rules that follow from this:

- **Never print with `printf` while the mode is on.** The BIOS still thinks it's in text mode and writes the characters
  into video memory. All messages go through the GUI.
- The mouse driver (INT 33h) is used only for position and buttons, because CuteMouse can't draw in this mode. DeskMind draws
  its own pointer.
- SLIDES checks the machine first with `vid_detect()`: no VGA/EGA BIOS answers, model byte FFh at `FFFF:000E`, Tandy
  signature 21h at `FC00:0000`, and INT 15h AH=C0h succeeds (older 1000s return carry). DeskMind goes straight to `vid_reserve`.
