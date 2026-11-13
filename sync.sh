#!/bin/sh
# Install or update the harness, the playbook and the skills in ~/.claude (or $CLAUDE_CONFIG_DIR).
# Run it from a git clone of this repo: ./sync.sh
#
# Every installed file has one owner (the table is in harness/README.md, under Install):
# - this repo: AGENTS.md, rules/, agents/, .githooks/, the playbook (as knowledge/) and the skills.
#   Replaced on each sync; a copy you edited is kept beside the new one as <file>.mine-<time>.
# - you: CLAUDE.md (created only if missing) and your own rules, skills and agents. Never touched.
# - shared: settings.json and .gitignore. Installed if missing; after that, sync only shows what
#   changed here since your last sync, for you to merge by hand.
# The first sync only adds what's missing. Nothing is ever deleted: a file this repo drops is moved
# aside as <file>.dropped-<time>. What sync installed is recorded in .dojo/ inside the target.
set -eu

src=$(cd "$(dirname "$0")" && pwd)
dest=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
state=$dest/.dojo
stamp=$(date -u +%Y%m%dT%H%M%SZ)
tab=$(printf '\t')
nl='
'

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
# One cksum call for all of them: "checksum size path" per file, split on newlines only.
sums=$(cd "$src" && IFS=$nl && set -f && cksum $files)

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

# Copy a file into place with its mode. A file already there is swapped in one step.
put() {
  [ -d "${2%/*}" ] || mkdir -p "${2%/*}"
  if [ -e "$2" ] || [ -L "$2" ]; then
    cp -p "$1" "$2.sync-$stamp"
    mv -f "$2.sync-$stamp" "$2"
  else
    cp -p "$1" "$2"
  fi
}

# Move a file out of the way as <file>.<why>-<time>, never over another file. Prints the new path.
move_aside() {
  to=$dest/$1.$2-$stamp
  while [ -e "$to" ] || [ -L "$to" ]; do to=$to.1; done
  mv "$dest/$1" "$to"
  echo "${to#"$dest"/}"
}

if [ -f "$state/owned" ]; then first=no; else first=yes; fi
mkdir -p "$state"
: > "$state/owned.new"
installed=0 updated=0 unchanged=0
changed='' kept='' beside='' aside='' notes=''

# 1. This repo's files.
while read -r crc size file; do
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
  printf '%s\t%s %s\n' "$path" "$crc" "$size" >> "$state/owned.new"
done <<EOF
$sums
EOF

# 2. Files sync installed before that this repo no longer has: moved aside.
if [ "$first" = no ]; then
  gone=$(awk -F "$tab" 'NR == FNR { now[$1]; next } !($1 in now) { print $1 }' "$state/owned.new" "$state/owned")
  while IFS= read -r path; do
    if [ -n "$path" ] && { [ -e "$dest/$path" ] || [ -L "$dest/$path" ]; }; then
      aside="$aside    $(move_aside "$path" dropped)$nl"
    fi
  done <<EOF
$gone
EOF
fi
mv -f "$state/owned.new" "$state/owned"
echo "$version" > "$state/version"

# 3. Shared files: yours once installed. Show only what changed here since the last sync.
shared() {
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
  cp -p "$new" "$last"
}
shared settings.json settings.json.synced
shared .gitignore gitignore.synced

# 4. CLAUDE.md is yours: created only if missing.
if [ ! -e "$dest/CLAUDE.md" ] && [ ! -L "$dest/CLAUDE.md" ]; then
  put "$src/harness/CLAUDE.md" "$dest/CLAUDE.md"
  notes="${notes}CLAUDE.md: created with the line @AGENTS.md; add your own lines below it$nl"
elif ! grep -qs '^@.*AGENTS\.md' "$dest/CLAUDE.md"; then
  notes="${notes}CLAUDE.md: add the line @AGENTS.md to it, or Claude Code won't load AGENTS.md$nl"
fi

# 5. Summary.
echo "sync: $version into $dest"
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

# 6. The guard: the hook, the names list, and git running the hook if git versions the target.
problems=''
if [ ! -x "$dest/.githooks/pre-commit" ]; then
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
