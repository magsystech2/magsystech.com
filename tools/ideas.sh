#!/bin/zsh
# New ideas from the ideas page. Without anything: the ones waiting to be read. "all" lists every idea with its votes.
# "open 3", "planned 3", "done 3" or "hidden 3" changes idea 3. "remove 3" deletes it and its votes for good.
cd ${0:A:h}/.. || exit 1
ask() { npx --yes wrangler d1 execute app-ideas --remote --command "$1" }
case "$1:$2" in
  :) ask "SELECT id, app, title, detail, made FROM ideas WHERE status = 'waiting' ORDER BY id" ;;
  all:) ask "SELECT id, app, status, votes, title, made FROM ideas ORDER BY votes DESC, id" ;;
  (open|planned|done|hidden):<1->) ask "UPDATE ideas SET status = '$1' WHERE id = $2 RETURNING id, title, status" ;;
  remove:<1->) ask "DELETE FROM ideas WHERE id = $2 RETURNING id, title" ;;
  *) sed -n 2,3p $0; exit 1 ;;
esac
