# SmallTV buddy

[![CI](https://github.com/NenadGvozdenac/smalltv-buddy/actions/workflows/ci.yml/badge.svg)](https://github.com/NenadGvozdenac/smalltv-buddy/actions/workflows/ci.yml)

A little pixel robot on your desk that shows what Claude Code is doing, how much of your usage limits is left,
how warm your computer runs, and what Spotify is playing.

<p>
  <img src="../web/img/working-edit.gif" width="200" alt="The robot writing code, with usage bars below">
  <img src="../web/img/needs-approval.gif" width="200" alt="The robot waving in an orange frame: I need you">
  <img src="../web/img/winter-done.gif" width="200" alt="The robot in a hat and scarf, done">
  <img src="../web/img/summer-done.gif" width="200" alt="The robot in swimming trunks, done">
</p>

It runs on a **GeekMagic SmallTV-Ultra** with its stock firmware: nothing to flash, no cable except power. Your
computer draws the animations and sends them over your local network.

## What's on the screen

- **Top:** the project. With several busy sessions, a dot for each. When the robot sleeps, also the time.
- **Middle:** the robot and what Claude is doing right now.
- **Bottom:** the 5-hour and 7-day usage limits, with the percentage used and when each one resets. The bar is green,
  amber from 60% and red from 85%.

### At work

| | | |
|:---:|:---:|:---:|
| <img src="../web/img/working-edit.gif" width="200" alt="Writing code"><br>Editing files | <img src="../web/img/working-run.gif" width="200" alt="Running"><br>Running a command | <img src="../web/img/working-read.gif" width="200" alt="Reading"><br>Reading code |
| <img src="../web/img/working-web.gif" width="200" alt="Browsing"><br>On the web | <img src="../web/img/working-agent.gif" width="200" alt="Delegating"><br>A sub-agent helps | <img src="../web/img/working-other.gif" width="200" alt="Working"><br>Any other tool |
| <img src="../web/img/thinking.gif" width="200" alt="Thinking"><br>Thinking | <img src="../web/img/compacting.gif" width="200" alt="Tidying memory"><br>Compacting the chat | <img src="../web/img/sleep.gif" width="200" alt="Sleeping"><br>Asleep after 3 quiet minutes |

### When it wants your attention

| | | |
|:---:|:---:|:---:|
| <img src="../web/img/needs-approval.gif" width="200" alt="Waiting for approval"><br>Waiting for approval | <img src="../web/img/needs-question.gif" width="200" alt="Has a question"><br>Has a question | <img src="../web/img/needs-plan.gif" width="200" alt="Plan ready"><br>A plan to review |
| <img src="../web/img/done.gif" width="200" alt="Done"><br>Done, and how long it took | <img src="../web/img/party.gif" width="200" alt="Committed"><br>A commit, push or pull request | <img src="../web/img/passed.gif" width="200" alt="Tests passed"><br>Tests passed |
| <img src="../web/img/error.gif" width="200" alt="An error"><br>A command failed | | |

### Dressed for the weather (optional)

If you [set your town](#set-it-up), the robot dresses for the weather there. The temperature itself isn't shown.

| | | |
|:---:|:---:|:---:|
| <img src="../web/img/winter.gif" width="200" alt="Hat and scarf at work"><br>Below 0 °C: a hat and a scarf | <img src="../web/img/winter-sleep.gif" width="200" alt="Asleep in a hat and scarf"><br>Asleep in the cold | <img src="../web/img/winter-done.gif" width="200" alt="Done, in a hat and scarf"><br>Done, and still warm |
| <img src="../web/img/summer.gif" width="200" alt="Swimming trunks at work"><br>25 °C or more: swimwear | <img src="../web/img/summer-helper.gif" width="200" alt="The helper in swimwear too"><br>The helper dresses up too | <img src="../web/img/summer-done.gif" width="200" alt="Done, in swimming trunks"><br>Off to the beach |

### While VS Code is closed

The robot only comes out while VS Code is open. The rest of the time the screen shows how the computer is doing:

| | |
|:---:|:---:|
| <img src="../web/img/pc.gif" width="200" alt="CPU and GPU temperatures, memory and network"><br>Temperatures, memory and network | <img src="../web/img/pc-hot.gif" width="200" alt="The same, running hot"><br>Amber from 70 °C, red from 85 °C |

While Spotify is playing, they take turns every 30 seconds with the song:

<p>
  <img src="../web/img/song.gif" width="200" alt="Now playing: the cover, the song, the artist and how far along it is">
</p>

| What | Where it comes from |
|---|---|
| CPU and GPU temperature | [MSI Afterburner](https://www.msi.com/Landing/afterburner), which has to be running |
| Memory temperature | [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) (optional), running as administrator with *Options > Remote Web Server > Run* on |
| Memory in use, network speed | Windows |
| The song and its cover | Windows, from the Spotify app on this computer. No account or sign-in needed |

Whatever can't be read shows `--`. This part is Windows only: elsewhere the robot is always there.

### GTA mode

```
python smalltv.py mode gta
```

A neon beach at sunset, wanted stars, and a job to do. The robot wears a flowery shirt, and still dresses for the
weather if you set your town. `python smalltv.py mode normal` brings the usual look back; both switch right away.

| | | |
|:---:|:---:|:---:|
| <img src="../web/img/gta-edit.gif" width="200" alt="Writing code at sunset"><br>Writing code | <img src="../web/img/gta-wanted.gif" width="200" alt="Wanted, with five stars and a police car"><br>Claude needs you: you're wanted | <img src="../web/img/gta-done.gif" width="200" alt="Mission passed"><br>Done: mission passed |
| <img src="../web/img/gta-party.gif" width="200" alt="Cash raining down"><br>A commit: cash secured | <img src="../web/img/gta-error.gif" width="200" alt="Wasted, all in grey"><br>A command failed | <img src="../web/img/gta-sleep.gif" width="200" alt="Asleep on the beach at night"><br>Asleep at the safehouse |

## Set it up

You need Python 3.10 or newer, Claude Code, and the
screen on the same network as the computer. Built and tested on Windows with Python 3.14, the VS Code extension and
firmware Ultra-V9.0.54.

1. **Put the screen on your Wi-Fi.** A new one opens a hotspot called `GIFTV`. Join it, open
   `http://192.168.4.1/network.html`, choose your 2.4 GHz network and enter its password. The screen then shows its new
   address.
2. **Get the code and connect Claude Code:**

   ```
   git clone https://github.com/NenadGvozdenac/smalltv-buddy
   cd smalltv-buddy/desktop
   python -m pip install -r requirements.txt
   python install.py --dry-run
   python install.py
   ```

   With `--dry-run` it only shows the result. Without it, it adds hooks to `~/.claude/settings.json`, after making a backup
   next to it.
3. **Set your town** (optional), so the robot dresses for its weather:

   ```
   python smalltv.py city Belgrade
   ```

4. **Start with Windows** (optional), so the computer's temperatures show before you open VS Code:

   ```
   python smalltv.py autostart on
   ```

5. **Start a new Claude Code session.** The updater starts by itself and finds the screen on your network.

## Everyday use

| Command | What it does |
|---|---|
| `python smalltv.py status` | Is it running, which screen, which town, where the log is |
| `python smalltv.py off` | Stops it and gives the screen back its own theme |
| `python smalltv.py on` | Starts it again |
| `python smalltv.py usage` | Prints the current usage limits |
| `python smalltv.py mode gta` | GTA mode (`mode normal`: the usual look) |
| `python smalltv.py sensors` | Prints what this computer's sensors say |
| `python smalltv.py autostart off` | Doesn't start with Windows |
| `python smalltv.py city off` | No clothes for the weather |
| `python smalltv.py set-ip 192.168.1.50` | Use this address, if the screen isn't found by itself |
| `python install.py --uninstall` | Removes the hooks and the autostart, and gives the screen back |

## Settings

They live in `%LOCALAPPDATA%\smalltv-buddy\config.json` (elsewhere: `~/.cache/smalltv-buddy/`). Changes apply right away.

| Key | Default | Meaning |
|---|---|---|
| `pc_stats` | `true` | Show the computer's temperatures while the editor is closed; `false` keeps the robot |
| `spotify` | `true` | Show the song that's playing, in turn with the temperatures |
| `swap_sec` | `30` | How long each of those two stays, in seconds |
| `pc_every_sec` | `4` | How often the computer's numbers may change on the screen |
| `away_sec` | `120` | Seconds after a power cut or a crash until the screen shows its own clock (30 or more) |
| `clock_brightness` | `15` | How bright that clock is after a shutdown, in percent |
| `monitor_url` | `http://127.0.0.1:8085/data.json` | LibreHardwareMonitor's web server |
| `editors` | `["Code.exe"]` | The programs that bring the robot out |
| `mode` | `normal` | How it looks: `normal` or `gta` |
| `cold_below` | `0` | Colder than this (°C): hat and scarf |
| `warm_from` | `25` | This warm or more (°C): swimwear |
| `sleep_after_min` | `3` | Minutes after finishing before the robot falls asleep |
| `clock_after_min` | `0` | Quiet minutes before the screen returns to its own clock; `0` means never |

## How it works

```
Claude Code -- hooks ----------> one small file per session --+
Claude Code -- get_usage ------> usage limits ----------------+--> updater --> GIF --> SmallTV
Open-Meteo  -- temperature ----> the robot's clothes ---------+
```

- **Hooks** note what each session is doing. They print nothing and take about 0.1 s each.
- **The updater** is one background process. It keeps finished animations on the screen itself, so going back to one it
  has shown before takes about a second and doesn't upload anything. It keeps at most 24 of its own pictures there and
  never deletes yours.
- **Usage** comes from Claude Code's own `get_usage` request, asked every 3 minutes while you work, every 15 when
  it's quiet, and not at all while the editor is closed. No prompt is sent, so it costs no tokens. The request isn't a documented API: if an update changes it, the
  bars show `--`.
- **The computer's sensors** are read every second. The screen gets new numbers at most every 4 seconds, only on a real
  change. Every picture is written to its flash memory, which wears out
  with use. Raise `pc_every_sec` to be gentler.
- **The weather for the clothes** comes from [Open-Meteo](https://open-meteo.com) every 30 minutes, without an account. Only the town's
  name and coordinates are sent.

### When the computer is off

The screen shows its own clock, with nothing but the time. It returns to the robot when the computer does.

- **Shutting down, restarting or going to sleep** (Windows): right away, dimmed to 15%.
- **A power cut or a crash:** about two minutes after the last sign of life. The screen does this by itself, but only from the
  computer's temperatures or the sleeping robot. If the robot was in the middle of something, it stays. The brightness doesn't change.

The second one uses the stock firmware's own theme switching: the updater moves its deadline every 40 seconds, and the
firmware ignores it while a picture of more than two frames plays. The screen gets its time zone from the computer. `off`
puts back every other setting it changed.

## Changing it

Everything below happens in this folder, `desktop`. The code is in four small layers. Dependencies only point inwards, and a test keeps it that way.

| Layer | What's in it | May use |
|---|---|---|
| `buddy/domain` | The rules: what an event means (`events.py`), what to show (`view.py`). No files, no network | nothing else |
| `buddy/infra` | The outside world: the screen, Claude Code's usage, the weather, files, processes | `domain` |
| `buddy/ui` | Drawing: the robot, its clothes, every scene and text (`render.py`), the GTA mode (`gta.py`) | `domain` |
| `buddy/app` | What gets run: the hook, the updater, the command line, the installer | everything |

After a visual change, raise `VERSION` in `render.py`, so pictures already stored on the screen are redrawn.

```
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests     # touches neither the real screen nor your settings
python -m ruff check .
python smalltv.py preview ../web/img     # redraws every picture here and on the website
```

GitHub Actions runs the linter and the tests on every push to `main` and every pull request, on Windows and Linux. A
version tag also publishes a release, once everything passes:

```
git tag v1.0.0
git push origin v1.0.0
```

An unofficial fan project, not affiliated with Anthropic, GeekMagic, Spotify or Rockstar Games. The GTA mode is an homage drawn
from scratch, with no game art in it.

Inspired by [claude-desk-buddy](https://github.com/MihajloSremac/claude-desk-buddy). The robot and the code here are
its own.
