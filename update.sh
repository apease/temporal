#!/usr/bin/env bash
# update.sh: put this directory (the SUMO Gregorian calendar theory, "temporal") on
# GitHub the first time, and commit and push its changes every time after that.
#
# Usage: ./update.sh [OPTIONS]
#   -m MESSAGE       the commit message (default: "Update <date>: <changed paths>")
#   -r OWNER/NAME    the GitHub repository to create or push to (default: the existing
#                    origin remote; else $TEMPORAL_REPO; else YOUR-GITHUB-LOGIN/temporal)
#   --private        create the GitHub repository as private (default: public)
#   --no-push        commit, but don't push (and don't create the GitHub repository)
#   -n, --dry-run    show what would be committed and pushed, and change nothing
#   -h, --help       this help
#
# Steps:
#   1. If this directory is not yet a git repository of its own, it becomes one. When
#      temporal-history.bundle is here, the repository starts from the history in it
#      (branch main), so the earlier commits are kept; the files in this directory
#      stay exactly as they are and become the next commit.
#   2. Every change in this directory is committed: new, changed and deleted files,
#      except what .gitignore lists (LMDB databases, Python caches, the bundle).
#   3. The first time, the GitHub repository is created with the GitHub CLI (gh) and
#      becomes the origin remote. When origin already has commits this clone lacks,
#      they are brought in first (git pull --rebase).
#   4. The branch is pushed to origin.
#
# This directory may sit inside another git checkout (such as ~/workspace); the script
# only ever uses the repository in this directory itself.
set -euo pipefail
if [ -t 1 ]; then B=$'\e[1m' G=$'\e[32m' R=$'\e[31m' N=$'\e[0m'; else B="" G="" R="" N=""; fi
step() { echo "${B}==> $*${N}"; }
ok()   { echo "    ${G}ok${N} $*"; }
die()  { echo "${R}error:${N} $1" >&2; shift; for h in "$@"; do echo "  -> $h" >&2; done; exit 1; }
usage() { sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'; }

MESSAGE="" REPO="${TEMPORAL_REPO:-}" VISIBILITY=--public PUSH=1 DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    -m) [ $# -ge 2 ] || die "-m needs a message"; MESSAGE="$2"; shift ;;
    -r) [ $# -ge 2 ] || die "-r needs OWNER/NAME"; REPO="$2"; shift ;;
    --private) VISIBILITY=--private ;;
    --public) VISIBILITY=--public ;;
    --no-push) PUSH=0 ;;
    -n|--dry-run) DRY=1 ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option $1" "see ./update.sh --help" ;;
  esac
  shift
done
command -v git >/dev/null 2>&1 || die "git is not installed"

HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
export GIT_DIR="$HERE/.git" GIT_WORK_TREE="$HERE"   # never the enclosing checkout's repository
BRANCH=main
BUNDLE="$HERE/temporal-history.bundle"

# ---------------------------------------------------------------- 1. the repository
step "Repository $HERE"
if [ ! -d "$HERE/.git" ]; then
  if [ "$DRY" = 1 ]; then
    echo "    would create a git repository here$([ -f "$BUNDLE" ] && echo ", starting from the history in $(basename "$BUNDLE")")"
  else
    git init -q -b "$BRANCH" "$HERE"
    if [ -f "$BUNDLE" ]; then
      git fetch -q --update-head-ok "$BUNDLE" "$BRANCH:$BRANCH"
      git reset -q "$BRANCH"          # index from the history; the files here stay as they are
      ok "created, with the history of $(basename "$BUNDLE") ($(git rev-list --count "$BRANCH") commits)"
    else
      ok "created"
    fi
  fi
else
  BRANCH="$(git rev-parse --abbrev-ref HEAD)"
  [ "$BRANCH" != HEAD ] || die "the repository is not on a branch (detached HEAD)" "git checkout main"
  ok "branch $BRANCH"
fi

# .gitignore: generated and transport files stay out of the repository
for pattern in '__pycache__/' '*.lmdb/' 'temporal-history.bundle'; do
  if ! grep -qxF "$pattern" .gitignore 2>/dev/null; then
    if [ "$DRY" = 1 ]; then echo "    would add $pattern to .gitignore"; else echo "$pattern" >> .gitignore; fi
  fi
done

# ---------------------------------------------------------------- 2. commit
step "Committing local changes"
if [ "$DRY" = 1 ] && [ ! -d "$HERE/.git" ]; then
  echo "    would commit every file here except those .gitignore lists"
else
  if [ "$DRY" = 1 ]; then
    git status --short | sed 's/^/    /'
  else
    git add -A
    if git diff --cached --quiet; then
      ok "nothing to commit"
    else
      git diff --cached --stat | tail -n 1 | sed 's/^/    /'
      if [ -z "$MESSAGE" ]; then
        paths="$(git diff --cached --name-only | sed 's|/.*||' | sort -u | head -n 6 | paste -sd ' ' -)"
        MESSAGE="Update $(date +%Y-%m-%d): $paths"
      fi
      git commit -q -m "$MESSAGE"
      ok "committed $(git log -1 --format='%h %s' | cut -c1-80)"
    fi
  fi
fi
[ "$PUSH" = 1 ] || { echo "${B}done:${N} committed (not pushed)"; exit 0; }

# ---------------------------------------------------------------- 3. the GitHub repository
step "GitHub repository"
if git remote get-url origin >/dev/null 2>&1; then
  ok "origin is $(git remote get-url origin)"
else
  command -v gh >/dev/null 2>&1 || die "no origin remote, and the GitHub CLI (gh) is not installed" \
    "install gh and run gh auth login, or add a remote yourself: git remote add origin URL"
  gh auth status >/dev/null 2>&1 || die "the GitHub CLI is not logged in" "gh auth login"
  [ -n "$REPO" ] || REPO="$(gh api user --jq .login)/temporal"
  if gh repo view "$REPO" >/dev/null 2>&1; then
    url="https://github.com/$REPO.git"
    if [ "$DRY" = 1 ]; then echo "    would use the existing $url as origin"; else git remote add origin "$url"; ok "origin is $url (existing repository)"; fi
  elif [ "$DRY" = 1 ]; then
    echo "    would create the ${VISIBILITY#--} GitHub repository $REPO and make it origin"
  else
    # Not --source: gh would look for the enclosing checkout's repository.
    gh repo create "$REPO" "$VISIBILITY" \
      --description "Gregorian calendar arithmetic in SUMO (SUO-KIF), with tests for Sigma-rs and Vampire" >/dev/null
    git remote add origin "https://github.com/$REPO.git"
    ok "created ${VISIBILITY#--} repository https://github.com/$REPO"
  fi
fi

# ---------------------------------------------------------------- 4. push
step "Pushing $BRANCH"
if [ "$DRY" = 1 ]; then echo "${B}dry run:${N} nothing was changed"; exit 0; fi
if git ls-remote --exit-code --heads origin "$BRANCH" >/dev/null 2>&1; then
  git fetch -q origin "$BRANCH"
  if ! git merge-base --is-ancestor "origin/$BRANCH" "$BRANCH"; then
    git pull -q --rebase origin "$BRANCH" || die "bringing in the commits on GitHub failed" \
      "resolve the conflict (git status), then: git rebase --continue && ./update.sh"
    ok "rebased onto origin/$BRANCH"
  fi
fi
git push -q -u origin "$BRANCH" || die "git push failed" "check your GitHub credentials (gh auth login)"
ok "pushed $(git log -1 --format=%h) to $(git remote get-url origin)"
echo "${B}done${N}"
