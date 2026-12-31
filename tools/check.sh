#!/bin/zsh
# wrangler runs this before every deploy (wrangler.jsonc, "build"): only the newest main goes online, because one deploy
# replaces every page and the request pages' code
[[ $WRANGLER_COMMAND == dev ]] && exit 0
cd ${0:A:h}/.. || exit 1
stop() { print "$1 Nothing was published."; exit 1 }
git fetch -q https://github.com/magsystech2/magsystech.com main || stop "GitHub can't be reached."
python3 tools/requests/build.py > /dev/null || stop "The feature request pages can't be built."
[[ -z "$(git status --porcelain)" ]] || stop "Something isn't committed, or a finished page is missing or old."
[[ "$(git rev-parse HEAD)" == "$(git rev-parse FETCH_HEAD)" ]] || stop "This isn't the newest main."
for page in site/*/ideas.html; do # four of these apps' pages are copies from their own repositories
  for name link in privacy 'ideas#keep' support 'ideas"'; do
    file=${page:h}/$name.html
    [[ ! -e $file ]] || grep -q $link $file || stop "$file doesn't link to the feature request page anymore."
  done
done
# AlbumVault Pro's policy is on its own website and promises to say so first. If that can't be reached, this doesn't stop.
policy=$(curl -fsSL --max-time 20 https://magsystech2.github.io/photovault-site/privacy.html) || exit 0
[[ $policy == *'albumvault-pro/ideas#keep'* ]] || stop "AlbumVault Pro's own policy doesn't name the feature request page."
