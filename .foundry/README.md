# Review the blog archive

The archive heading is a Jekyll data field. Jekyll still owns the list, its
order, dates, and routes from the existing post front matter. No post list is
copied into a second design model. The current published mount stays `/blog`;
only the advertised origin changes from the dead legacy address to the Pages
address already serving the site.

From the repo root, with Python 3.9+, Bundler 2.6.3 and locked gems installed:

```sh
baseline=fd83f4c73f075c83cb72c0989130cd3cc6bb9d95
.foundry/review-archive.sh "$baseline" HEAD > /tmp/blog-archive.json
.foundry/review-archive.sh "$baseline" HEAD --negative-control > /tmp/blog-negative.json
```

The second command intentionally fails after changing the archive response,
not its model, by stripping `/blog` from one post link. The article endpoint
and feed remain reachable independently. The checks serve a disposable build
from the exact candidate commit, using the normal Gemfile.lock, and make no
live writes. The fixed BDD expectations are independently authored against
the current public URLs; the runtime never generates them from the model.

Render either JSON with the Foundry `foundryreview` CLI from
`modeling/lifecycle`. A matching case does not approve a release or verify a
new hostname. DNS and Pages settings are outside the trial.
