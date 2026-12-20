<div align="center">

<a href="https://smalltv-buddy.vercel.app"><img src="web/img/share.png" width="820" alt="A tiny robot that shows what Claude Code is doing: the robot on a small screen, in front of a pixel sunset"></a>

# SmallTV buddy

A little pixel robot on your desk that follows Claude Code,<br>
so you can see from across the room whether it's working, finished, or waiting for you.

**[Website](https://smalltv-buddy.vercel.app)** &nbsp;·&nbsp; **[Set it up](#set-it-up)** &nbsp;·&nbsp; **[Every screen and setting](desktop/README.md)**

</div>

## What it shows

| | | |
|:---:|:---:|:---:|
| <img src="web/img/working-edit.gif" width="220" alt="The robot writing code, with usage bars below"><br>**What Claude is doing**<br>and how much of your limits is left | <img src="web/img/needs-approval.gif" width="220" alt="The robot waving in an orange frame: I need you"><br>**When it needs you**<br>to approve, answer or review a plan | <img src="web/img/party.gif" width="220" alt="Confetti over the robot: committed"><br>**When it's good news**<br>a commit, passed tests, a finished job |
| <img src="web/img/pc.gif" width="220" alt="Processor and graphics card temperatures, memory and network"><br>**How your computer runs**<br>while VS Code is closed | <img src="web/img/song.gif" width="220" alt="Now playing: the cover, the song and the artist"><br>**What Spotify is playing**<br>in turn with the temperatures | <img src="web/img/gta-wanted.gif" width="220" alt="Wanted, with five stars and a police car"><br>**GTA mode**<br>the same news on a neon beach |

## Set it up

You need a **GeekMagic SmallTV-Ultra** on your Wi-Fi, **Claude Code** in VS Code, and **Python 3.10** or newer. The
screen keeps its stock firmware: there's nothing to flash.

```
git clone https://github.com/NenadGvozdenac/smalltv-buddy
cd smalltv-buddy/desktop
python -m pip install -r requirements.txt
python install.py
```

Then start a new Claude Code session, and the robot wakes up. The [full guide](desktop/README.md#set-it-up) also covers
connecting a new screen to Wi-Fi and starting with Windows.

## How it works

```mermaid
flowchart LR
    A[Claude Code] -- hooks --> C[Updater on your computer]
    B[Sensors and Spotify] --> C
    C -- animations over Wi-Fi --> D[SmallTV]
```

The pictures go straight from your computer to the screen, and checking your limits costs no tokens.
[More about how it works](desktop/README.md#how-it-works)

## What's in here

| Folder | What it is |
|---|---|
| [`desktop`](desktop) | The program that follows Claude Code and draws on the screen |
| [`web`](web) | The [website](https://smalltv-buddy.vercel.app), and every picture used here |

---

<sub>An unofficial fan project, not affiliated with Anthropic, GeekMagic, Spotify or Rockstar Games. Inspired by
[claude-desk-buddy](https://github.com/MihajloSremac/claude-desk-buddy).</sub>
