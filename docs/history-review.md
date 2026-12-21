# Reviewing a public snapshot

Review the exact commit and its ancestors before publishing a branch. Keep
raw reports under `build/` and inspect them locally. A clean working tree can
still have deleted files, personal addresses or private URLs in its history.

## Baseline

The initial review on 2026-12-22 covered all 44 commits reachable from
`326c154`, including 445 distinct file contents and 106 historical paths.
Gitleaks 8.16.0 reported no matches. A separate pass checked commit messages,
author and committer identities, filenames and file contents.

- Commit identities used a project contributor's handle and a local noreply
  address. The handle is visible in Git history.
- The home paths in the source refer to the test desktop's synthetic user.
  The IPv4 address in the diagnostics test is a documentation example.
- Long hexadecimal strings in the installer are checksums of older files
  used for upgrades. The unrelated widget name in the install test checks
  that other widgets survive installation and removal.
- No private server URLs, credentials, local captures, personal settings or
  bundled binaries were identified. These checks apply only to that snapshot.

## Before each publication

Start with a full clone. Run the following locally from the repository root
with the candidate checked out. Use Gitleaks 8.16's command syntax below.

```sh
git rev-parse --is-shallow-repository    # must print false
git status --short
git rev-list --max-parents=0 HEAD
git rev-list --count HEAD
git log --format=fuller HEAD
git log --format= --name-only HEAD | sort -u
gitleaks detect --redact --log-opts=HEAD
```

1. Check each new identity, message, merge parent and tag annotation. Verify
   that every reachable commit belongs in the public history.
2. Inspect changes since the last reviewed commit, including files deleted
   again within that range. Look for private hosts, home directories, contact
   details, local paths, settings exports and data collected on real machines.
   Inspect screenshots and archives separately. A scanner cannot establish
   whether every match or omission is safe to share.
3. Inspect the release archive's file list and contents. Build from tracked
   files, keep reports out of the archive and publish only the reviewed
   branch or tag. Never mirror unrelated refs.
