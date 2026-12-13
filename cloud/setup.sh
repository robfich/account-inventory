# account-inventory: load the skills and the standing instruction in every cloud session.
# Never fails the session start: a network hiccup only skips the update.
SRC=/tmp/account-inventory-src
rm -rf "$SRC"
if git clone --quiet --depth 1 https://github.com/robfich/account-inventory.git "$SRC"; then
  mkdir -p ~/.claude/skills
  cp -r "$SRC"/skills/* ~/.claude/skills/
  touch ~/.claude/CLAUDE.md
  if ! grep -q '<!-- account-inventory -->' ~/.claude/CLAUDE.md; then
    cat "$SRC/cloud/CLAUDE.md" >> ~/.claude/CLAUDE.md
  fi
fi
true
