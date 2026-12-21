HALO 2.1.1 • Windows 10 (1809+) and Windows 11

Extract the whole folder. Double-click Start Halo.cmd. Recommended Python
3.12 with Tcl/Tk and pip. The launcher installs missing graphics, media and
Windows libraries from PyPI on first use. Keep its console open.

PLAY
Start a song in your normal player. Halo reads the Windows media session.
Artwork falls back to original abstract art if unavailable. Controls from
left to right are back 10 seconds, previous, play/pause, next, forward 10
seconds. Support depends on your player. Click Lyrics or press F11.
Overlay is the compact desktop caption mode. Search lets you correct the
title and artist or use a manual clock. Choose Start at 0:00 when starting
the song if your player does not expose its timeline.

LYRICS AND PRIVACY
Online mode requests synced lyrics from LRCLIB using the title and artist.
No API key or manual downloads. Lyrics stay in RAM by default. Halo does
not send audio to LRCLIB. The Windows meter measures output levels.
Google Search is not queried. Unsynced or missing tracks cannot display
timed lyrics. Automatic English-letter display supports Telugu, Hindi, Tamil,
Malayalam and Kannada. Other scripts use best-effort AnyAscii fallback.
This is phonetic spelling, not English translation. Switch off Show lyrics
in English letters in Search for native text. Fonts are bundled for the
five scripts. Exact pronunciation and worldwide coverage vary by song. When only line timestamps exist, the app estimates word timing.

CINEMA SHORTCUTS
B / arrows    Cycle scenes
V             Choose a local looping video or GIF
P             Choose a video or photo (also Settings > Video / Photo)
R             Reshuffle the Constellation path
C             Cycle 18 palettes
E             Cycle 10 lighting effects
L             Constellation, Lines or Spotlight
F             Choose the 120, 60 or 30 fps target
I             Toggle measured render fps
Esc / F11     Return to player (click also exits)
Space         Play/pause on accelerated Cinema; toggle lights on dashboard

Settings has the color grid, custom pickers, effect menu, glow controls,
lyric styles, scene picker, wallpaper, screen and frame-rate selector.
Choose Midnight + Champagne + Constellation for the gold star look.
In Constellation, the star path changes automatically every 10 words.
Press V and choose the included Aurora-Loop.mp4 to try video wallpaper.
Movies and GIFs loop silently, beginning again when the file ends. Photos
pan in an 18-second loop. A jump between dissimilar first and last frames
is normal. H.264 MP4 is recommended. The selected file stays on your disk.
The application saves your choices and wallpaper path on normal exit in
%LOCALAPPDATA%\Halo\settings.json. Keep the wallpaper file in place.
For best performance use Midnight and Constellation. Animated scene
textures update separately from lyrics on the accelerated renderer.
Video decoding and 4K displays can lower frame rate. 120 fps is a target.
Cinema is an application view and does not change Windows lock settings.

OPTIONAL OFFLINE MODE
In Search, enable "Use offline library and save new matches" to read and
write %LOCALAPPDATA%\Halo\TeluguLyrics.sqlite3. Existing files stay intact.
Import LRC also enables this option. For bulk lookup run Save Songs.cmd
to check the 96 starter title/artist pairs. They are suggestions only.
unmatched.txt lists failures. To supply your own pairs, drag a UTF-8
text file with one Title|Artist per line onto Save Songs.cmd. A compatible
classic SQLite database containing tracks(id,name,artist_name) and
lyrics(track_id,synced_lyrics) can also be dropped onto it. This only
imports timed entries containing Telugu script and may take hours.
The bundled sample database has one original Halo Vennela demo.

TESTS
Run py -3.12 -m unittest -v in this folder after installing dependencies.
The bundled Noto fonts are covered by Noto-LICENSE.txt.
