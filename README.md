# SmallTV buddy

[![CI](https://github.com/NenadGvozdenac/smalltv-buddy/actions/workflows/ci.yml/badge.svg)](https://github.com/NenadGvozdenac/smalltv-buddy/actions/workflows/ci.yml)
[![Website](https://github.com/NenadGvozdenac/smalltv-buddy/actions/workflows/web.yml/badge.svg)](https://github.com/NenadGvozdenac/smalltv-buddy/actions/workflows/web.yml)

A little pixel robot on your desk that shows what Claude Code is doing, how much of your usage limits is left,
how warm your computer runs, and what Spotify is playing. It runs on a **GeekMagic SmallTV-Ultra** with its stock
firmware.

<p>
  <img src="web/img/working-edit.gif" width="200" alt="The robot writing code, with usage bars below">
  <img src="web/img/needs-approval.gif" width="200" alt="The robot waving in an orange frame: I need you">
  <img src="web/img/gta-edit.gif" width="200" alt="GTA mode: writing code on a beach at sunset">
  <img src="web/img/song.gif" width="200" alt="Now playing: the cover, the song and the artist">
</p>

```
git clone https://github.com/NenadGvozdenac/smalltv-buddy
cd smalltv-buddy/desktop
python -m pip install -r requirements.txt
python install.py
```

Every screen, setting and command is in the **[program's README](desktop/README.md)**.

## What's in here

| Folder | What it is |
|---|---|
| [`desktop`](desktop) | The program: it follows Claude Code, draws the pictures and sends them to the screen |
| [`web`](web) | The website: plain HTML, CSS and JavaScript with nothing to build, and the pictures both READMEs use |

## The website

To see it on your computer, run `python -m http.server -d web` and open `http://localhost:8000`.
`python web/check.py` finds broken links and missing pictures.

GitHub Actions checks it on every pull request that changes it, and publishes it to [Vercel](https://vercel.com) on
every such push to `main`. That needs one secret in the repository, `VERCEL_TOKEN`, made in
[your Vercel account](https://vercel.com/account/tokens):

```
gh secret set VERCEL_TOKEN
```

The token can be limited to the one project, whose IDs are in [`web.yml`](.github/workflows/web.yml): change them to publish
to a project of your own. Until the secret is there, publishing is skipped.

An unofficial fan project, not affiliated with Anthropic, GeekMagic, Spotify or Rockstar Games.
