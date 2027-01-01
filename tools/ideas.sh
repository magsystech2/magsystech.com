#!/bin/zsh
# The feature requests. Without anything: the ones waiting to be read. "all" lists every request with its votes.
# "open 3" shows request 3 on its page, "planned 3" and "done 3" mark it, "waiting 3" takes it off. "remove 3" deletes it and its votes for good.
# "clear 120-480" deletes the unread ones from 120 to 480 for good, after a flood of nonsense.
cd ${0:A:h}/.. || exit 1
# Without its log files, which would keep a copy of the visitors' words on this Mac
ask() { WRANGLER_WRITE_LOGS=false npx --yes wrangler d1 execute app-ideas --remote --command "$1" }
case "$1:$2" in
  :) ask "SELECT id, app, title, detail, made FROM ideas WHERE status = 'waiting' ORDER BY id" ;;
  all:) ask "SELECT id, app, status, votes, title, made FROM ideas ORDER BY votes DESC, id" ;;
  (waiting|open|planned|done):<1->) ask "UPDATE ideas SET status = '$1' WHERE id = $2 RETURNING id, title, status" ;;
  remove:<1->) ask "DELETE FROM ideas WHERE id = $2 RETURNING id, title" ;;
  clear:<1->-<1->) ask "DELETE FROM ideas WHERE status = 'waiting' AND id BETWEEN ${2%-*} AND ${2#*-} RETURNING id" ;;
  *) sed -n 2,4p tools/ideas.sh; exit 1 ;;
esac
