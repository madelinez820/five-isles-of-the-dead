# Isle of the Dead: music and sound

`out/isle` is a new recording rendered for this project with sampled instruments. It is not a recording of a live orchestra.

## Files (each as .ogg Vorbis and .m4a AAC, stereo, 44.1 kHz)
| file | length | level | use |
|---|---|---|---|
| isle | 162.54 s | -20 LUFS, peak -4.6 dBFS | loops |
| sea | 33.99 s | -31 LUFS | loops |
| wind | 37.99 s | -31 LUFS | loops |
| step1..6 | 1.55 s | peak about -10 dBFS | wet footsteps |
| stone1..4 | 1.5 s | peak about -10 dBFS | steps on stone |
| knock | 9 s | peak -3 dBFS | one knock, long echo |

Loop with Web Audio (`AudioBufferSourceNode.loop = true`), not `<audio loop>`, which can add a gap. The loops already contain the
reverb of their own ending, so they start on sound, not silence: fade in over 1-2 s on first play.

## Sources and licences
- **Composition**: Sergei Rachmaninoff, *Isle of the Dead*, op. 29 (1909), given in the brief as public domain.
- **Score read for the transcription**: full score, Muzyka, Moscow 1973 printing, University of Toronto copy on the Internet Archive,
  https://archive.org/details/31761034864975 . The item states no licence. Only the notes were used; no page image is in `out/`.
  This is a later printing, not the 1909 Gutheil edition.
- **Instruments, and the bass drum inside the knock**: VSCO 2 Community Edition, Versilian Studios / Sam Gossner,
  https://github.com/sgossner/VSCO-2-CE , CC0 1.0 (LICENSE in the repository). The readme asks for credit where applicable.
- **Contact sound in the knock**: "Knock on door.wav" by Asud12, https://commons.wikimedia.org/wiki/File:Knock_on_door.wav , CC0 1.0.
- **Sea, wind, footsteps, all reverbs**: synthesised here (`tools/ambience.py`, `tools/hall.py`). No recordings used.

### Existing recordings
None with a clear open licence for the recording was found on Internet Archive, Wikimedia Commons or IMSLP, or in a web search that
included Musopen. The Internet Archive copies checked (Ashkenazy, Svetlanov, Horenstein, Reiner, Mitropoulos) state no licence. IMSLP
has only a computer rendition (CC0, MuseScore); it was not used.

### Sites that do not allow automated downloads
IMSLP and Sibley (University of Rochester) both exclude automated downloads in robots.txt. Three IMSLP download links were requested
before that was read; they returned only a redirect page. The Sibley score PDF was downloaded before its robots.txt was read, then
deleted unopened apart from its page count. Nothing from either is used.

## What was transcribed
Bars 1-48 (score pages 3-8, up to one bar before the page turn), all parts, in `tools/score.py`, in written pitch.
Order played: **bars 1-48, then 9-12, 5-8, 1-4**, and round to bar 1.

## Approximate, or not Rachmaninoff's
- The jump from bar 48 back to bar 9 is an edit made for the loop. In the score the music goes on building.
- Tempo is about quarter = 56 (score: 60), with small invented rubato. Dynamics follow the printed marks but the exact levels are a choice.
- Bar 14, harp, first chord is printed C-F; played C-E, as in bar 13 and in the strings of the same bar. Probably a misprint.
- Bar 47, violas have G natural against G sharp in the second violins. Played as printed.
- Substitutes: cor anglais = oboe, bass clarinet = clarinet, contrabassoon = bassoon, each repitched; stopped horns = muted horn;
  string mutes = filtering; double basses = a solo bass, one sample per written part; timpani retuned from other pitches.
- Bowing and phrasing are simplified: slurs are approximated from bar and beat position.

## How it was checked
Nobody has listened to it: it was made without the ability to hear, using measurements only. Every instrument/pitch pair was tested alone for
tuning (`tuning.py`); written notes from A3 up were looked for in the mix (438 of 459 stood out; the other 21 are masked or too quiet to tell);
the loop joins were measured on the decoded .ogg and .m4a files (`verify.py`).

## Rebuild
`samples.py`, then `render.py src/work/isle.wav src/work`, `ambience.py src/work`, `encode.sh src/work out`.
