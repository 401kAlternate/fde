# Publish the Relay wiki to GitHub's native Wiki tab

The canonical, version-controlled knowledge base is [Home](wiki/Home.md), with
17 content pages and a sidebar. It is immediately readable from the repository.
The native Wiki is a separate Git repository; changes to main do not
automatically populate the Wiki tab.

## First native publication

A repository maintainer with authenticated GitHub access must enable Wikis
in repository settings, if needed, and create the initial Wiki Home page
in the GitHub web interface before cloning its separate Git repository.
See [GitHub's guide](https://docs.github.com/en/communities/documenting-your-project-with-wikis/adding-or-editing-wiki-pages).

In a local authenticated Git environment, start from the repository root:

```sh
git pull --ff-only
python scripts/export_wiki.py ../relay-wiki-export
git clone https://github.com/401kAlternate/fde.wiki.git ../fde-wiki
```

The exporter creates a new directory containing native-style page links and
the sidebar. It never writes to the Wiki itself or uses credentials. Inspect
the cloned wiki first; preserve any existing content. If the current Home is
only the newly created placeholder, replace it with the exported Home after
review; otherwise merge useful content manually. On a POSIX shell:

```sh
cp -i ../relay-wiki-export/*.md ../fde-wiki/
cd ../fde-wiki
git status
git diff
git add -- *.md
git diff --cached
git commit -m "Publish Relay FDE wiki"
git push
```

For Windows PowerShell, use `Copy-Item ../relay-wiki-export/*.md ../fde-wiki/ -Confirm` instead of
`cp -i`. Review each overwrite. If the remote has changed, pull and reconcile
the changes normally; **never force push**. Verify the native Wiki Home, sidebar
and at least one page in the GitHub UI after publishing.

## Updating

Edit the sources in `docs/wiki/` through normal PRs, then export into a fresh
directory and repeat the review/copy/commit process. Keep links, source claims
and page count current. No automatic Wiki write workflow or external credentials
are required. If native publication is unavailable, use the stable
[repository wiki index](wiki/Home.md) instead.
