"""Update checker: asks GitHub whether the repo has a newer release than this copy.  Read-only, nothing is downloaded."""
import json
import re
import urllib.request

VERSION = "1.0.0"                    # bump this each time you publish a release (tag it v1.0.1 etc. on GitHub)


def _nums(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:4]) or (0,)


def check(repo, current=VERSION, timeout=8):
    """-> (newer: bool, tag, page_url, notes).  Raises on network / bad repo."""
    repo = (repo or "").strip().strip("/")
    if repo.startswith("http"):
        repo = re.sub(r"^https?://github\.com/", "", repo).removesuffix(".git")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("Set 'Update repo' to owner/name (for example yourname/deerdec-lite).")
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/latest",
                                 headers={"User-Agent": "DeerDec-update-check", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode("utf-8"))
    tag = d.get("tag_name") or ""
    return _nums(tag) > _nums(current), tag, d.get("html_url") or f"https://github.com/{repo}/releases", (d.get("body") or "")[:600]
