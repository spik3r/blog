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

Run the custom root using the existing preview overlay:

```sh
.foundry/review-archive.sh "$baseline" HEAD --custom-root > /tmp/blog-root.json
.foundry/review-archive.sh "$baseline" HEAD --custom-root --negative-control > /tmp/blog-root-negative.json
```

Both profiles build and serve the exact candidate commit with the pinned
Gemfile.lock. Both check the generated archive link and follow it to the dated
article, verify the index and article canonical URLs, discover the Atom feed
and article entry, and load CSS advertised by both pages. They also check the
portfolio backlink without contacting that external site.

The two negative controls intentionally fail the archive case by removing
`/blog` from one link in the mounted build or adding it in the root preview.
They mutate the served response, not the candidate or expectation fixture.
The direct article, feed and CSS cases should still pass. The fixed BDD
expectations are independent of the Jekyll build and its config overlays.

Render any evidence JSON with the Foundry `foundryreview` CLI from
`modeling/lifecycle`. A matching case does not approve a release or verify a
new hostname. DNS and Pages settings are outside the trial.

To preview the intended custom root without making it live, build a disposable
checkout with the explicit local overlay:

```sh
BUNDLE_FROZEN=true JEKYLL_ENV=production bundle _2.6.3_ exec jekyll build   --config _config.yml,.foundry/pages-custom-root.yml --destination /tmp/blog-root-preview
```

This overlay proves layout/path handling only. It does not verify custom-domain
ownership, DNS, certificate readiness or the actual hosted build.
