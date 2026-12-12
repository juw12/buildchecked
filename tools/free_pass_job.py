"""Answer a "free first pass" form: find the repository link, fetch it, run buildcheck, write the comment.

Runs inside GitHub Actions. Reads ISSUE_BODY and GITHUB_TOKEN from the environment and writes comment.md.
It fetches the target repository and reads its files. It never runs anything from it.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildcheck

LINK = re.compile(r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]{1,100})")
MAX_REPO_KB = 400000
FOOTER = (
    "\n---\nThis is the free first pass: a script that reads files. It is strict and sometimes wrong, "
    "and it runs none of your code. What it does and does not look at: "
    "https://juw12.github.io/buildchecked/method.html\n\n"
    "A full check is read by an engineer: https://juw12.github.io/buildchecked/#price\n"
)


def finish(text):
    with open("comment.md", "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text[:60000] + FOOTER)
    return 0


def repo_facts(owner, name):
    request = urllib.request.Request("https://api.github.com/repos/%s/%s" % (owner, name))
    request.add_header("Accept", "application/vnd.github+json")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    match = LINK.search(os.environ.get("ISSUE_BODY", ""))
    if not match:
        return finish("No link to a public GitHub repository was found in the form. "
                      "Open a new form and paste a link such as `https://github.com/owner/project`.")
    owner, name = match.group(1), match.group(2)
    if name.endswith(".git"):
        name = name[:-4]
    name = name.rstrip(".")
    try:
        facts = repo_facts(owner, name)
    except Exception:
        return finish("The repository `%s/%s` could not be read. Is it public, and is the link right?" % (owner, name))
    if facts.get("private"):
        return finish("`%s/%s` is private. The first pass takes public repositories only." % (owner, name))
    if facts.get("size", 0) > MAX_REPO_KB:
        return finish("`%s/%s` is %d MB, over the %d MB the first pass takes."
                      % (owner, name, facts["size"] // 1000, MAX_REPO_KB // 1000))
    environment = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    clone = subprocess.run(
        ["git", "-c", "core.symlinks=false", "clone", "--depth", "1", "--no-recurse-submodules",
         "https://github.com/%s/%s.git" % (owner, name), "target"],
        capture_output=True, text=True, timeout=240, env=environment)
    if clone.returncode != 0:
        return finish("`%s/%s` could not be fetched." % (owner, name))
    commit = subprocess.run(["git", "-C", "target", "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True, timeout=30).stdout.strip()
    report = buildcheck.check("target")
    text = buildcheck.to_markdown(report, "%s/%s at commit %s" % (owner, name, commit))
    return finish(text)


if __name__ == "__main__":
    sys.exit(main())
