<div align="center">

# ✦　H A L O　✦

**Turn your desktop into a lyric cinema.**

Watch the word you're singing light up, then shrink into a star as the next one takes the stage.

![Halo version 2.1.1](https://img.shields.io/badge/HALO-2.1.1-FFD998?style=for-the-badge&labelColor=171521)
![Windows 10 and 11](https://img.shields.io/badge/Windows-10%20%2F%2011-63C9FF?style=for-the-badge&labelColor=171521)
![Python 3.12 recommended](https://img.shields.io/badge/Python-3.12-00F9BC?style=for-the-badge&labelColor=171521)
![Target up to 120 FPS](https://img.shields.io/badge/Target-120%20FPS-FF91DB?style=for-the-badge&labelColor=171521)

[**Start here**](#quick-start)　·　[Looks](#the-lookbook)　·　[Shortcuts](#cinema-controls)　·　[Languages](#sing-in-your-script)　·　[Fixes](#troubleshooting)　·　[Code](#inside-halo)

</div>

---

## Quick start

1. **Extract the entire ZIP.** Keep the scripts, fonts and video together. Halo runs on Windows 10 version 1809 or later and Windows 11.
2. **Install [Python 3.12](https://www.python.org/downloads/windows/)** with **pip** and **Tcl/Tk** enabled if you don't already have them.
3. **Double-click [Start Halo.cmd](Start%20Halo.cmd).** The launcher installs missing packages from PyPI on first use. Leave the console open.
4. **Play a song in your usual music app.** When its title appears in Halo, click **Lyrics** or press <kbd>F11</kbd>.

> [!TIP]
> **Try this on your first chorus.** Open **Settings** and choose **Midnight**, **Champagne** and **Constellation**. Enter Cinema, then tap <kbd>R</kbd> to draw a new path through the stars.

### Pick your view

| View | What you see | How to use it |
| :--- | :--- | :--- |
| **Player** | Cover art, song title, artist and playback controls | Go back 10 seconds, skip back, play or pause, skip ahead, or jump forward 10 seconds |
| **Overlay** | Compact lyrics over your desktop | Click **Overlay** to keep working while you sing along |
| **Cinema** | Fullscreen lyrics, lighting and a moving background | Press <kbd>F11</kbd> to enter and <kbd>Esc</kbd> to return |

Playback controls depend on what your player exposes through Windows Media Sessions. Cinema leaves your Windows screen saver and lock settings unchanged.

## The lookbook

Mix a scene, palette, lighting effect and lyric style in **Settings**. These are combinations you can build with the included controls.

| Mood | Scene | Palette | Effect | Lyrics |
| :--- | :--- | :--- | :--- | :--- |
| 🌙 **After midnight** | Midnight | Champagne | Beat sweep | Constellation |
| 🕹️ **Electric city** | Neon rain | Arcade | Wave | Lines |
| 🧊 **Blue hour** | Moonrise | Glacier | Breathe | Spotlight |
| ☀️ **Solar rush** | Eclipse | Solar flare | Comet | Constellation |
| 🪩 **Northern lights** | [Aurora-Loop.mp4](Aurora-Loop.mp4) | Aurora | Aurora | Lines |

**Constellation** connects words with fine lines and four-point stars. The path changes every ten words. **Lines** keeps three rows in view so you can read ahead. **Spotlight** gives one word the entire screen.

<details>
<summary><b>✦ Build a custom look</b> · 18 palettes, 10 effects and your own wallpaper</summary>

Choose a palette or use the two custom color pickers. Adjust the glow, then try one of these effects.

| Feel | Effects |
| :--- | :--- |
| Subtle | Steady · Breathe · Color shift |
| Rhythmic | Music sync · Beat sweep · Wave |
| Sweeping color | Rainbow · Comet · Aurora · Triple orbit |

Press <kbd>V</kbd> and select the bundled **Aurora-Loop.mp4** for an eight-second loop. For your own media, open **Settings → Video / Photo**.

- **Video and GIF** loop silently. Try H.264 MP4 first. MOV, MKV, WebM and M4V are also supported. Choose a clip with similar first and last frames for a smooth loop.
- **Photos** pan on an 18-second loop. Choose PNG, JPG, JPEG, WebP or BMP.
- **Keep the file in place.** Halo remembers its path when you close the app normally.

</details>

## Cinema controls

| Key | Action | Key | Action |
| :---: | :--- | :---: | :--- |
| <kbd>B</kbd> or arrows | Cycle scenes | <kbd>L</kbd> | Switch lyric style |
| <kbd>C</kbd> | Change palette | <kbd>E</kbd> | Change lighting effect |
| <kbd>V</kbd> | Pick a video or GIF | <kbd>P</kbd> | Pick a photo or video |
| <kbd>R</kbd> | Reshuffle the star path | <kbd>I</kbd> | Show measured FPS |
| <kbd>F</kbd> | Cycle 120, 60 and 30 FPS targets | <kbd>Esc</kbd> | Exit Cinema |

<kbd>F11</kbd> toggles Cinema. Clicking in Cinema also exits. <kbd>Space</kbd> controls playback in accelerated Cinema and toggles the lights on the dashboard.

> [!NOTE]
> **120 FPS is a target.** Press <kbd>I</kbd> to check actual performance. For smoother motion, start with **Midnight + Constellation**. Video decoding and 4K displays can lower the frame rate. The accelerated renderer updates background textures separately from lyric motion.

## Sing in your script

Open **Search → Show lyrics in English letters** to read the pronunciation in Latin letters. Turn it off to see the original script. The words keep their original language and meaning.

| Language | Original | Example pronunciation |
| :--- | :--- | :--- |
| Telugu | నా ప్రేమ | naa prema |
| Hindi | मेरा दिल | mera dil |
| Tamil | வணக்கம் தமிழ் | vanakkam thamizh |
| Malayalam | എന്റെ പ്രണയം | ente pranayam |
| Kannada | ನನ್ನ ಪ್ರೀತಿ | nanna preeti |

Halo bundles Noto fonts for these five scripts. Other scripts use a best-effort AnyAscii fallback. Spelling can vary by song.

### How lyrics reach the screen

1. **Detect** — Windows shares the active track's title, artist and available playback position.
2. **Match** — Halo looks up synchronized lyrics on [LRCLIB](https://lrclib.net/). No API key or manual lyric download is needed.
3. **Time** — Halo uses word timestamps when available. If the track only has line timestamps, it estimates the timing of each word.
4. **Draw** — The chosen lyric style follows playback. Version 2.1.1 filters duplicate timestamps and keeps a single shrinking outgoing label to reduce double pops.

**Privacy** · Online lookup sends track metadata to LRCLIB. Audio stays on your device. Reactive lighting reads the Windows output level. By default, fetched lyrics stay in memory for the session.

<details>
<summary><b>✦ Save songs for offline playback or import your own lyrics</b></summary>

In **Search**, enable **Use offline library and save new matches**. The library stores synchronized text. You still play the music in your usual player.

| To do this | Follow these steps |
| :--- | :--- |
| Add one timed song | Choose **Import LRC** and select a UTF-8 file with title and artist tags or a filename like `Artist - Title.lrc`. Importing enables offline mode. |
| Try the starter list | Run [Save Songs.cmd](Save%20Songs.cmd). The 96 entries in [starter.txt](starter.txt) are search requests. Availability depends on LRCLIB. |
| Use your own list | Drag a UTF-8 text file onto **Save Songs.cmd**. Put one `Title\|Artist` pair on each line. Check `unmatched.txt` for misses. |
| Import a classic SQLite catalog | Drop a compatible database onto **Save Songs.cmd**. The bulk importer selects timed Telugu entries and can take hours. |

Example playlist using the bundled demo title and a fictional second track

~~~text
Halo Vennela|Halo
City Lights|Example Artist
~~~

The bundled [TeluguLyrics.sqlite3](TeluguLyrics.sqlite3) contains one original demo. Your personal library and preferences are stored separately.

| Local file | Contents |
| :--- | :--- |
| `%LOCALAPPDATA%\Halo\TeluguLyrics.sqlite3` | Saved lyric matches and imports |
| `%LOCALAPPDATA%\Halo\settings.json` | Visual preferences and wallpaper path |

</details>

## Troubleshooting

| What happened? | Try this first |
| :--- | :--- |
| The launcher closes or Python is missing | Install Python 3.12 with Tcl/Tk and pip. Run the launcher from PowerShell to see its messages. |
| No song appears | Start playback in a player that shares a Windows media session, or enter the title and artist in **Search**. |
| The title is right but lyrics are blank | Check for a synchronized LRCLIB match. Plain text alone has no timing. Import a timed LRC if needed. |
| Lyrics drift or start late | Use **Earlier** or **Later** in half-second steps. If the player has no timeline, click **Start at 0:00** as you restart the song. |
| Words appear twice | Switch to **Spotlight** to isolate the active word. If repeats remain, check the LRC for duplicate lines with slightly different timestamps. |
| Letters appear as boxes | Extract all five bundled font files beside `halo.py` or turn on **Show lyrics in English letters**. |
| The wallpaper disappeared | Select it again if the source file moved or was renamed. |

## Inside Halo

<details>
<summary><b>Explore the source</b> · Start with halo.py and follow a song through the app</summary>

| Area | Files | Responsibility |
| :--- | :--- | :--- |
| Dashboard | [halo.py](halo.py) | App startup, settings, controls and UI updates |
| Playback | [player.py](player.py) · [transport.py](transport.py) | Read the Windows media session and send playback commands |
| Lyrics | [lyrics.py](lyrics.py) · [telugu.py](telugu.py) | Online matching, timing and English-letter rendering |
| Library | [catalog.py](catalog.py) · [collect.py](collect.py) | Store, import and collect timed tracks |
| Windows integration | [native.py](native.py) | Native Windows helpers |
| Visual design | [art.py](art.py) · [effects.py](effects.py) | Artwork, palettes and lighting |
| Motion | [constellation.py](constellation.py) · [cinema.py](cinema.py) | Star paths, lyric layout and animation |
| Rendering | [gpu.py](gpu.py) · [worlds.py](worlds.py) · [wallpaper.py](wallpaper.py) | Accelerated drawing, scene generation and local media |

**Run from PowerShell** in the extracted folder

~~~powershell
& ".\Start Halo.cmd"
~~~

**Run the test suite** after installing dependencies with Python 3.12

~~~powershell
py -3.12 -m unittest -v
~~~

The bundled Noto fonts are covered by [Noto-LICENSE.txt](Noto-LICENSE.txt). See [README.txt](README.txt) for the plain-text Windows instructions.

</details>

---

<div align="center">

**✦　One word at a time. One sky per song.　✦**

[Back to quick start ↑](#quick-start)

</div>
