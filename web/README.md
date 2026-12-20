# The website

[smalltv-buddy.vercel.app](https://smalltv-buddy.vercel.app): plain HTML, CSS and JavaScript, with nothing to build. The
pictures in `img` are shared with the READMEs.

From this folder:

```
python -m http.server     # shows it at http://localhost:8000
python check.py           # finds broken links and missing pictures
```

## Publishing

[GitHub Actions](../.github/workflows/web.yml) checks the site on every pull request that changes it, and publishes it to
[Vercel](https://vercel.com) on every such push to `main`.

That needs one secret in the repository: a [Vercel token](https://vercel.com/account/tokens), which can be limited to the
one project. Without it, publishing is skipped.

```
gh secret set VERCEL_TOKEN
```

To publish to a project of your own, change the two IDs in `web.yml`.
