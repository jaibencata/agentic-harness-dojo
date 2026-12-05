#!/bin/sh
# Install or update the harness, the playbook and the skills in ~/.claude (or $CLAUDE_CONFIG_DIR).
# Run it from a git clone of this repo:
#   ./sync.sh                         everything
#   ./sync.sh <path>...               only these paths of this repo, as CHANGELOG.md lists them,
#                                     such as skills/motion-deck or playbook
#   ./sync.sh --dry-run [<path>...]   what sync would do; nothing is changed
#
# Every installed file has one owner (the table is in harness/README.md, under Install):
# - this repo: AGENTS.md, rules/, agents/, .githooks/, the playbook (as knowledge/) and the skills.
#   Replaced on each sync; a copy you edited is kept beside the new one as <file>.mine-<time>.
# - you: CLAUDE.md (created only if missing) and your own rules, skills and agents. Never touched.
# - shared: settings.json and .gitignore. Installed if missing; after that, sync only shows what
#   changed here since your last sync, for you to merge by hand.
# The first sync only adds what's missing. Nothing is ever deleted: a file this repo drops is moved
# aside as <file>.dropped-<time>. What sync installed is recorded in .dojo/ inside the target.
# With paths, only the files at or under them are installed, updated or moved aside. The record of
# the others stays as it was, so a later sync still knows them. settings.json and .gitignore change
# only when named exactly (harness/settings.json, harness/.gitignore). CLAUDE.md, created only if
# missing, comes with harness/AGENTS.md. CLAUDE.md is yours, so picking harness/CLAUDE.md never
# changes anything: sync only says how to compare it with this repo's, or how to create it.
set -eu

src=$(cd "$(dirname "$0")" && pwd)
dest=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
state=$dest/.dojo
stamp=$(date -u +%Y%m%dT%H%M%SZ)
tab=$(printf '\t')
nl='
'

dry=no
if [ "${1:-}" = --dry-run ]; then dry=yes; shift; fi
# The picked paths, one per line, without a leading ./ or a trailing /. None means everything.
# harness/CLAUDE.md is not one of them: it only asks for the note below.
picks=''
claude_md=no
for arg in "$@"; do
  case $arg in
    -*) echo "sync: unknown option $arg; the only option is --dry-run, given first" >&2; exit 1 ;;
  esac
  arg=${arg#./}
  while [ "$arg" != "${arg%/}" ]; do arg=${arg%/}; done
  if [ -z "$arg" ]; then
    echo "sync: an empty path picks nothing; name one such as skills/<name>, or give none to sync everything" >&2
    exit 1
  fi
  if [ "$arg" = harness/CLAUDE.md ]; then claude_md=yes; continue; fi
  picks="$picks$arg$nl"
done
picks=${picks%"$nl"}

# How to compare your CLAUDE.md with this repo's, or how to create it. With "with" in $1, harness/AGENTS.md
# is picked too, and step 4 creates a missing CLAUDE.md, so there's nothing to say about one.
claude_note() {
  if [ -e "$dest/CLAUDE.md" ] || [ -L "$dest/CLAUDE.md" ]; then
    echo "CLAUDE.md: yours, never changed by sync. Compare it with this repo's: diff $dest/CLAUDE.md $src/harness/CLAUDE.md"
  elif [ "$1" != with ]; then
    echo "CLAUDE.md: missing; sync harness/AGENTS.md to create it with the line @AGENTS.md"
  fi
}
# Picked alone, harness/CLAUDE.md gets its note and nothing else: not even .dojo/ is written.
if [ "$claude_md" = yes ] && [ -z "$picks" ]; then
  claude_note alone
  exit 0
fi

# The lines of stdin whose first field is a picked path or under one; with "out" in $1, the other
# lines instead. With "installed" in $1, the first field is a path in the target, mapped back to this repo's.
pick_filter() {
  SYNC_PICKS=$picks awk -F "$tab" -v how="$1" '
    BEGIN { n = split(ENVIRON["SYNC_PICKS"], p, "\n") }
    {
      f = $1
      if (how ~ /installed/) {
        if (index(f, "knowledge/") == 1) f = "playbook/" substr(f, 11)
        else if (index(f, "skills/") != 1) f = "harness/" f
      }
      hit = 0
      for (i = 1; i <= n; i++) if (f == p[i] || index(f, p[i] "/") == 1) hit = 1
      if (hit != (how ~ /out/)) print
    }'
}

# Whether a path of this repo is picked, by itself or a folder above it: always, when nothing is.
picked() { [ -z "$picks" ] || [ -n "$(printf '%s\n' "$1" | pick_filter repo)" ]; }

# Whether a path of this repo is picked by its exact name: always, when nothing is.
named() { [ -z "$picks" ] || printf '%s\n' "$picks" | grep -qxF -- "$1"; }

# Git in this clone. GIT_DIR and GIT_WORK_TREE, if set, are for the guard check at the end.
repo() { (unset GIT_DIR GIT_WORK_TREE; git -C "$src" -c core.quotePath=false "$@"); }

if ! repo rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "sync: run this from a git clone of the repo" >&2
  exit 1
fi
version="$(repo describe --always --dirty) $(repo log -1 --format=%cs)"
files=$(repo ls-files -- harness/AGENTS.md harness/rules harness/agents harness/.githooks playbook skills)
if [ -z "$files" ]; then
  echo "sync: found no harness, playbook or skills in $src" >&2
  exit 1
fi
# Each pick must name something this repo installs now, or installed before (so a dropped file can be
# moved aside). The shared files and CLAUDE.md are picked by name.
if [ -n "$picks" ]; then
  all=$picks
  while IFS= read -r picks; do
    case $picks in harness/settings.json|harness/.gitignore) continue ;; esac
    if [ -z "$(printf '%s\n' "$files" | pick_filter repo)" ] \
      && { [ ! -f "$state/owned" ] || [ -z "$(pick_filter installed < "$state/owned")" ]; }; then
      echo "sync: this repo installs nothing at $picks. Pick paths as CHANGELOG.md lists them, such as" >&2
      echo "  skills/<name>, playbook, harness/rules, harness/agents, harness/AGENTS.md or harness/settings.json" >&2
      exit 1
    fi
  done <<EOF
$all
EOF
  picks=$all
  files=$(printf '%s\n' "$files" | pick_filter repo)
fi
# One cksum call for all of them: "checksum size path" per file, split on newlines only.
sums=''
if [ -n "$files" ]; then sums=$(cd "$src" && IFS=$nl && set -f && cksum $files); fi

# A file's checksum and size, as cksum prints them.
sig() { cksum < "$1"; }

# Same bytes and the same exec bit, so a mode change here counts as a change.
same() {
  cmp -s "$1" "$2" || return 1
  if [ -x "$1" ]; then [ -x "$2" ]; else [ ! -x "$2" ]; fi
}

# The checksum recorded for an installed path at the last sync; empty if sync never installed it.
recorded() {
  if [ -f "$state/owned" ]; then
    awk -F "$tab" -v p="$1" '$1 == p { print $2 }' "$state/owned"
  fi
}

# Copy a file into place with its mode. A file already there is swapped in one step. A dry run copies nothing.
put() {
  [ "$dry" = no ] || return 0
  [ -d "${2%/*}" ] || mkdir -p "${2%/*}"
  if [ -e "$2" ] || [ -L "$2" ]; then
    cp -p "$1" "$2.sync-$stamp"
    mv -f "$2.sync-$stamp" "$2"
  else
    cp -p "$1" "$2"
  fi
}

# Move a file out of the way as <file>.<why>-<time>, never over another file. Prints the new path.
# A dry run only prints it.
move_aside() {
  to=$dest/$1.$2-$stamp
  while [ -e "$to" ] || [ -L "$to" ]; do to=$to.1; done
  [ "$dry" = yes ] || mv "$dest/$1" "$to"
  echo "${to#"$dest"/}"
}

if [ -f "$state/owned" ]; then first=no; else first=yes; fi
# A dry run keeps its working record in a temporary folder and writes nothing in the target.
if [ "$dry" = yes ]; then
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
else
  work=$state
  mkdir -p "$state"
fi
: > "$work/owned.new"
installed=0 updated=0 unchanged=0
changed='' kept='' beside='' aside='' notes=''

# 1. This repo's files.
while read -r crc size file; do
  [ -n "$file" ] || continue
  case $file in
    harness/*) path=${file#harness/} ;;
    playbook/*) path=knowledge/${file#playbook/} ;;
    *) path=$file ;;
  esac
  new=$src/$file
  cur=$dest/$path
  if [ ! -e "$cur" ] && [ ! -L "$cur" ]; then
    put "$new" "$cur"
    installed=$((installed + 1))
    if [ "$first" = no ]; then changed="$changed    added    $path$nl"; fi
  elif same "$new" "$cur"; then
    unchanged=$((unchanged + 1))
  else
    was=$(recorded "$path")
    if [ -z "$was" ]; then
      kept="$kept    $path$nl"
    elif [ "$(sig "$cur")" = "$was" ]; then
      put "$new" "$cur"
      updated=$((updated + 1))
      changed="$changed    updated  $path$nl"
    else
      beside="$beside    $(move_aside "$path" mine)$nl"
      put "$new" "$cur"
      updated=$((updated + 1))
    fi
  fi
  printf '%s\t%s %s\n' "$path" "$crc" "$size" >> "$work/owned.new"
done <<EOF
$sums
EOF

# 2. Files sync installed before that this repo no longer has: moved aside. With picks, the record of
#    the files outside them is kept as it was, so only a picked file can count as gone.
if [ "$first" = no ]; then
  if [ -n "$picks" ]; then pick_filter installed-out < "$state/owned" >> "$work/owned.new"; fi
  # FILENAME, not NR == FNR: owned.new can be empty when a pick's only files were all dropped.
  gone=$(awk -F "$tab" 'FILENAME == ARGV[1] { now[$1]; next } !($1 in now) { print $1 }' "$work/owned.new" "$state/owned")
  while IFS= read -r path; do
    if [ -n "$path" ] && { [ -e "$dest/$path" ] || [ -L "$dest/$path" ]; }; then
      aside="$aside    $(move_aside "$path" dropped)$nl"
    fi
  done <<EOF
$gone
EOF
fi
if [ "$dry" = no ]; then
  mv -f "$state/owned.new" "$state/owned"
  if [ -n "$picks" ]; then
    echo "$version, picked: $(printf '%s\n' "$picks" | paste -s -d ' ' -)" > "$state/version"
  else
    echo "$version" > "$state/version"
  fi
fi

# 3. Shared files: yours once installed. Show only what changed here since the last sync.
shared() {
  named "harness/$1" || return 0
  new=$src/harness/$1
  cur=$dest/$1
  last=$state/$2
  if [ ! -e "$cur" ] && [ ! -L "$cur" ]; then  # a link, even a broken one, is yours
    put "$new" "$cur"
    notes="$notes$1: installed$nl"
  elif [ ! -f "$last" ]; then
    if ! cmp -s "$new" "$cur"; then
      notes="$notes$1: yours is kept. Compare it with this repo's: diff $cur $new$nl"
    fi
  elif ! cmp -s "$last" "$new"; then
    notes="$notes$1: changed here since your last sync. Merge this into yours by hand:$nl"
    notes="$notes$(diff -u "$last" "$new" | sed -e "1s|.*|--- $1 at your last sync|" -e "2s|.*|+++ $1 now|" -e 's/^/    /')$nl"
  fi
  [ "$dry" = yes ] || cp -p "$new" "$last"
}
shared settings.json settings.json.synced
shared .gitignore gitignore.synced

# 4. CLAUDE.md is yours: created only if missing. It loads AGENTS.md, so it comes with that. Named with other
#    paths, harness/CLAUDE.md adds its note, checked before this step can create the file.
if [ "$claude_md" = yes ]; then
  if picked harness/AGENTS.md; then with=with; else with=without; fi
  note=$(claude_note "$with")
  if [ -n "$note" ]; then notes="$notes$note$nl"; fi
fi
if ! picked harness/AGENTS.md; then
  :
elif [ ! -e "$dest/CLAUDE.md" ] && [ ! -L "$dest/CLAUDE.md" ]; then
  put "$src/harness/CLAUDE.md" "$dest/CLAUDE.md"
  notes="${notes}CLAUDE.md: created with the line @AGENTS.md; add your own lines below it$nl"
elif ! grep -qs '^@.*AGENTS\.md' "$dest/CLAUDE.md"; then
  notes="${notes}CLAUDE.md: add the line @AGENTS.md to it, or Claude Code won't load AGENTS.md$nl"
fi

# 5. Summary.
if [ "$dry" = yes ]; then
  echo "sync --dry-run: nothing was changed. A sync of $version into $dest would do this:"
else
  echo "sync: $version into $dest"
fi
echo "  installed $installed, updated $updated, unchanged $unchanged"
printf '%s' "$changed"
if [ -n "$kept" ]; then
  echo "  already there and different from this repo's version, so left as they are; from the next"
  echo "  sync on, this repo's version goes in place and yours is kept beside it:"
  printf '%s' "$kept"
fi
if [ -n "$beside" ]; then
  echo "  you had edited these; this repo's version is in place again, and your copy is beside it:"
  printf '%s' "$beside"
fi
if [ -n "$aside" ]; then
  echo "  no longer in this repo, so moved aside:"
  printf '%s' "$aside"
fi
printf '%s' "$notes"
[ "$dry" = no ] || exit 0

# 6. The guard: the hook, the names list, and git running the hook if git versions the target.
problems=''
if [ ! -f "$dest/.githooks/pre-commit" ]; then
  problems="$problems  the hook isn't installed: $src/sync.sh harness/.githooks$nl"
elif [ ! -x "$dest/.githooks/pre-commit" ]; then
  problems="$problems  the hook can't run: chmod +x $dest/.githooks/pre-commit$nl"
fi
if [ ! -f "$HOME/.agent-harness.names" ]; then
  problems="$problems  the names list is missing: touch ~/.agent-harness.names, then add your employer's and customers' names, one per line$nl"
fi
top=$(git -C "$dest" rev-parse --show-toplevel 2>/dev/null || true)
if [ -n "$top" ] && [ "$(cd "$top" && pwd -P)" = "$(cd "$dest" && pwd -P)" ]; then
  if [ "$(git -C "$dest" config core.hooksPath || true)" != .githooks ]; then
    problems="$problems  git doesn't run the hook: git -C $dest config core.hooksPath .githooks$nl"
  fi
  if [ -n "$problems" ]; then
    printf 'guard: off\n%s' "$problems"
    exit 1
  fi
  echo "guard: on"
else
  echo "guard: $dest isn't a git repo yet. To version it with the guard:"
  echo "  cd $dest && git init && git config core.hooksPath .githooks"
  printf '%s' "$problems"
fi
