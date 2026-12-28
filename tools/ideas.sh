#!/bin/zsh
# New ideas from the two ideas pages. Without anything: the ones waiting. "open 3", "planned 3", "done 3" or "hidden 3" changes idea 3.
cd ${0:A:h}/.. || exit 1
ask() { npx wrangler d1 execute app-ideas --remote --command "$1" }
if (( $# == 0 )); then
  ask "SELECT id, app, title, detail, made FROM ideas WHERE status = 'waiting' ORDER BY id"
elif [[ $1 == (open|planned|done|hidden) && $2 == <1-> && $# == 2 ]]; then
  ask "UPDATE ideas SET status = '$1' WHERE id = $2"
else
  sed -n 2p $0; exit 1
fi
