"""Check literal archive expectations against a built Jekyll site at its real mount."""
import argparse
import hashlib
from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
import xml.etree.ElementTree as ET


class Elements(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.elements = []
        self.stack = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        item = [tag, dict(attrs), "", tuple(self.stack)]
        self.elements.append(item)
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input",
                       "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append(item)

    def handle_endtag(self, tag):
        for idx in reversed(range(len(self.stack))):
            if self.stack[idx][0] == tag:
                del self.stack[idx:]
                break

    def handle_data(self, data):
        for element in self.stack:
            element[2] += data

    def items(self, tag):
        return (item for item in self.elements if item[0] == tag)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def revision(ref):
    def git(*args):
        return subprocess.check_output(["git", *args])

    return {"label": git("rev-parse", ref).decode().strip(),
            "sha256": digest(git("show", ref + ":_config.yml"))}


def inspect(fetch, fixture, case):
    root, mount = fixture["origin"], fixture["index"]
    path = case["path"]
    if case["id"] == "archive_link":
        page = Elements(fetch(mount))
        links = [a for a in page.items("a") if a[2].strip() == case["heading"]]
        urls, dates = [], []
        for link in links:
            if not any(p[0] == "section" and p[1].get("aria-labelledby") ==
                       "post-archive-title" for p in link[3]):
                continue
            urls.append(link[1].get("href"))
            for tag, attrs, _, parents in page.items("time"):
                if any(p[0] == "li" and any(p is ancestor for ancestor in link[3])
                       for p in parents):
                    dates.append(attrs.get("datetime"))
        headings = [h[2].strip() for h in page.items("h2")
                    if h[1].get("id") == "post-archive-title"]
        canonicals = [a.get("href") for _, a, _, _ in page.items("link")
                      if a.get("rel") == "canonical"]
        return (
            headings == ["Posts"] and urls == [path] and dates == [case["date"]]
            and canonicals == [root + mount],
            f"Archive headings {headings}; hrefs {urls}; dates {dates}; canonical {canonicals}.",
        )
    if case["id"] == "article_reachable":
        page = Elements(fetch(path))
        headings = [h[2].strip() for h in page.items("h1")]
        canonicals = [a.get("href") for _, a, _, _ in page.items("link")
                      if a.get("rel") == "canonical"]
        return case["heading"] in headings and canonicals == [root + path], (
            f"HTTP 200; headings {headings}; canonical {canonicals}."
        )
    if case["id"] != "feed_discovery":
        raise ValueError("unknown fixture case")
    page = Elements(fetch(mount))
    links = [a.get("href") for _, a, _, _ in page.items("link")
             if a.get("rel") == "alternate" and a.get("type") == "application/atom+xml"]
    ns = "{http://www.w3.org/2005/Atom}"
    feed = ET.fromstring(fetch(path))
    article_links = [a.get("href") for a in feed.findall(f"{ns}entry/{ns}link")]
    expected_article = root + case["article_path"]
    return (
        links == [root + path] and feed.tag == ns + "feed" and expected_article in article_links,
        f"HTTP 200; alternate links {links}; "
        f"live article entry present: {expected_article in article_links}.",
    )


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("built_site", type=Path)
    args.add_argument("--baseline", required=True)
    args.add_argument("--candidate", default="HEAD")
    args.add_argument("--negative-control", action="store_true")
    cli = args.parse_args()
    if not (cli.built_site / "index.html").is_file():
        args.error("expected built site containing index.html")
    suite = Path(__file__).with_name("archive-bdd.json")
    raw = suite.read_bytes()
    fixture = json.loads(raw)
    if subprocess.check_output(["git", "show", cli.candidate + ":.foundry/archive-bdd.json"]) != raw:
        args.error("BDD bytes differ from the named candidate")
    baseline = revision(cli.baseline)
    candidate = revision(cli.candidate)
    results = []
    opener = build_opener(NoRedirect)
    with tempfile.TemporaryDirectory() as work:
        (Path(work) / "blog").symlink_to(cli.built_site.resolve(), target_is_directory=True)
        handler = partial(QuietHandler, directory=work)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            def fetch(path):
                if not path.startswith("/blog/") or urlsplit(path).netloc:
                    raise ValueError("only the mounted blog is checked")
                with opener.open(f"http://127.0.0.1:{server.server_port}{path}", timeout=5) as res:
                    if res.status != 200:
                        raise ValueError(f"expected HTTP 200, got {res.status}")
                    html = res.read().decode()
                if cli.negative_control and path == fixture["index"]:
                    old = fixture["cases"][0]["path"]
                    html = html.replace(f'href="{old}"', f'href="{old.removeprefix("/blog")}"')
                return html

            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for case in fixture["cases"]:
                    try:
                        matched, observed = inspect(fetch, fixture, case)
                    except (OSError, ValueError, ET.ParseError) as exc:
                        matched, observed = False, f"No successful response: {exc}"
                    results.append({key: case[key] for key in ("id", "title", "given", "when", "then")})
                    results[-1].update(expected=case["then"], observed=observed,
                                       status="matching" if matched else "divergent",
                                       source=".foundry/archive-bdd.json · " + case["id"],
                                       changeIds=["blog-archive"], requirementIds=[])
            finally:
                server.shutdown()
                thread.join()
    evidence = {
        "formatVersion": "foundry-review-evidence/v1",
        "title": "Blog archive and canonical review" + (" (negative control)" if cli.negative_control else ""),
        "baseline": baseline, "candidate": candidate, "observationRevision": candidate,
        "scenarioSuite": {"source": ".foundry/archive-bdd.json", "sha256": digest(raw)},
        "changes": [{"id": "blog-archive", "statement": "Keep the existing archive and feed on the live Pages mount.",
                     "source": "_config.yml, _data/post_archive.yml, _layouts/home.html"}],
        "requirements": [], "scenarios": results,
    }
    print(json.dumps(evidence, indent=2, ensure_ascii=False))
    if any(row["status"] != "matching" for row in results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
