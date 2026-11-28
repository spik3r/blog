# Review the blog archive

The archive heading is a Jekyll data field. Jekyll still owns the list, its
order, dates, and routes from the existing post front matter. No post list is
copied into a second design model. On hosted GitHub Pages, its native
production metadata supplies the URL and path prefix. Before a custom domain
is configured, the intended result is the live HTTPS `spik3r.github.io/blog/`
site; once the custom HTTPS root is active, Pages should supply that root.
An unauthenticated standalone GitHub metadata request, a local CNAME file or
an HTTP fallback is not deployment evidence. Check the live index, dated
article, Atom feed and CSS over HTTPS before updating public links.

From the repo root, with Python 3.9+, Bundler 2.6.3 and locked gems installed:

```sh
baseline=fd83f4c73f075c83cb72c0989130cd3cc6bb9d95
.foundry/review-archive.sh "$baseline" HEAD > /tmp/blog-archive.json
.foundry/review-archive.sh "$baseline" HEAD --negative-control > /tmp/blog-negative.json
```

The second command intentionally fails after changing the archive response,
not its model, by stripping `/blog` from one post link. The article endpoint
and feed remain reachable independently. The checks serve a disposable build
from the exact candidate commit and normal Gemfile.lock. The explicit
mounted overlay is only a local reproducibility input, not whatever Pages
currently reports. There are no live writes. The fixed BDD expectations are independently authored against
the current public URLs; the runtime never generates them from the model.

Render either JSON with the Foundry `foundryreview` CLI from
`modeling/lifecycle`. A matching case does not approve a release or verify a
new hostname. DNS and Pages settings are outside the trial.

To preview the intended custom root without making it live, build a disposable
checkout with the explicit local overlay:

```sh
BUNDLE_FROZEN=true JEKYLL_ENV=production bundle _2.6.3_ exec jekyll build   --config _config.yml,.foundry/pages-custom-root.yml --destination /tmp/blog-root-preview
```

This overlay proves layout/path handling only. It does not verify custom-domain
ownership, DNS, certificate readiness or the actual hosted build.
