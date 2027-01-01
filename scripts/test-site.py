#!/usr/bin/env python3
"""Offline regression tests for the archived Pages site and its workflows."""
import os
import re
import shlex
import subprocess
import sys
import tempfile
import textwrap
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
WORKFLOWS = ROOT / ".github" / "workflows"
HOME = "https://mugsun.com/"


class Page(HTMLParser):
    """Check the small pages' tag nesting and extract the inline script."""

    def __init__(self):
        super().__init__()
        self.stack = []
        self.scripts = []
        self.link = False
        self.canonicals = []
        self.noindex = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and attrs.get("http-equiv", "").strip().lower() == "refresh":
            raise ValueError("Meta refresh can loop on the production host")
        if tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            self.canonicals.append(attrs.get("href"))
        if tag == "meta" and attrs.get("name", "").lower() == "robots":
            self.noindex |= "noindex" in re.split(r"[,\s]+", attrs.get("content", "").lower())
        if tag == "a" and "body" in self.stack and attrs.get("href") == HOME:
            self.link = True
        if tag == "script":
            self.scripts.append("")
        if tag not in {"meta", "link", "br", "hr", "img", "input"}:
            self.stack.append(tag)

    def handle_data(self, data):
        if self.stack and self.stack[-1] == "script":
            self.scripts[-1] += data

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            raise ValueError(f"Unexpected closing tag </{tag}>")


REDIRECTS = r"""
const assert = require("node:assert/strict");
const script = require("node:fs").readFileSync(0, "utf8");
const vm = require("node:vm");
const home = "https://mugsun.com/";
const pages = "https://mugsun.github.io/mugsun-site";
const cases = [
  [home, null],
  [home + "boot/", null],
  [home + "?a=1#h", null, "MUGSUN.COM"],
  ["https://mugsun.com./", null],
  ["https://mugsun.com./boot/?a=1#h", null, "MUGSUN.COM."],
  ["https://mugsun.github.io//mugsun-site/boot/", home + "boot/"],
  ["https://mugsun.github.io///mugsun-site/", home],
  ["https://mugsun.github.io///MUGSUN-SITE///boot/?x=1#s", home + "boot/?x=1#s"],
  ["https://mugsun.github.io//mugsun-site-other/x", home + "mugsun-site-other/x"],
  [pages + "/", home],
  [pages + "/boot/?a=1#h", home + "boot/?a=1#h"],
  ["https://docs.mugsun.com/guide/start", home + "guide/start"],
  ["https://other.example///foo.example/x", home + "foo.example/x"],
  [pages + "?x=1#s", home + "?x=1#s"],
  [pages + "-other/a", home + "mugsun-site-other/a"],
  [pages + "///other.example/x", home + "other.example/x"],
  ["https://other.example/MUGSUN-SITE/a%2Fb?x=%26#s", home + "a%2Fb?x=%26#s"],
];
for (const [input, expected, host] of cases) {
  const {hostname, pathname, search, hash} = new URL(input);
  const calls = [];
  const location = {hostname: host || hostname, pathname, search, hash,
                    replace: url => calls.push(url)};
  vm.runInNewContext(script, {location}, {timeout: 1000});
  assert.deepEqual(calls, expected === null ? [] : [expected], input);
}
console.log(cases.length + " redirect cases passed for " + process.argv[1]);
"""


class SiteTests(unittest.TestCase):
    def test_no_custom_domain(self):
        self.assertFalse(os.path.lexists(ROOT / "CNAME"))

    def test_html_and_redirects(self):
        for name in ("index.html", "404.html"):
            with self.subTest(page=name):
                source = (ROOT / name).read_text(encoding="utf-8")
                self.assertTrue(source.lower().startswith("<!doctype html>"))
                page = Page()
                page.feed(source)
                page.close()
                self.assertEqual(page.stack, [])
                self.assertTrue(page.link)
                self.assertEqual(page.canonicals, [HOME] if name == "index.html" else [])
                self.assertEqual(page.noindex, name == "404.html")
                self.assertEqual(len(page.scripts), 1)
                subprocess.run(["node", "-e", REDIRECTS, name],
                               input=page.scripts[0], text=True, check=True)

    def mirror_shells(self):
        source = (WORKFLOWS / "mirror-cn.yml").read_text(encoding="utf-8")
        blocks = re.findall(r"^        run: \|\n((?:(?:          .*)?\n)+)", source + "\n", re.M)
        self.assertEqual(len(blocks), 2)
        return [textwrap.dedent(block) for block in blocks]

    def test_mirror_shell(self):
        for shell in self.mirror_shells():
            subprocess.run(["bash", "-n"], input=shell, text=True, check=True)
            self.assertTrue(shell.startswith("set -euo pipefail\n"))
            self.assertIn('export GIT_ASKPASS="$ASKPASS"', shell)
            self.assertIn("python3 scripts/mask-mirror.py --register", shell)
            self.assertIn('"refs/tags/v*:refs/tags/v*" 2>&1 | python3 scripts/mask-mirror.py', shell)
            command = shell.split("git push ", 1)[1].split("2>&1 | ", 1)[0]
            args = shlex.split(command.replace("\\\n", " "))
            self.assertEqual(
                args,
                [
                    "--no-follow-tags",
                    "$REMOTE_URL",
                    "refs/remotes/origin/main:refs/heads/main",
                    "refs/tags/v*:refs/tags/v*",
                ],
            )
            self.assertNotIn("--force", shell)
            self.assertNotIn("refs/tags/*", shell)
            self.assertNotIn("sed ", shell)

    def test_mirror_pipefail(self):
        # Exercise both real shell blocks with the transport replaced before execution.
        stub = r"""
fail_transfer() {
  printf 'error %s\n' "$MIRROR_TOKEN" >&2
  return 17
}
"""
        cases = [
            ("tok-a", 17, "::add-mask::tok-a\nerror ***\n"),
            ("", 0, "::notice::"),
            (" \t", 0, "::notice::"),
            ("a|b\r\nv1", 1, "::add-mask::a|b\n::add-mask::v1\n::error::"),
        ]
        for shell in self.mirror_shells():
            self.assertEqual(shell.count('git push --no-follow-tags "$REMOTE_URL"'), 1)
            script = stub + shell.replace(
                'git push --no-follow-tags "$REMOTE_URL"',
                'fail_transfer --no-follow-tags "$REMOTE_URL"',
            )
            self.assertNotIn("git push", script)
            for token, status, expected in cases:
                with self.subTest(token=token), tempfile.TemporaryDirectory() as tmp:
                    env = dict(PATH=os.environ["PATH"], RUNNER_TEMP=tmp, MIRROR_TOKEN=token,
                               MIRROR_HOST="mirror.example.test", MIRROR_ORG="org",
                               MIRROR_USER="user", REPO_NAME="site")
                    result = subprocess.run(["bash", "-c", script], cwd=ROOT, env=env,
                                            text=True, capture_output=True)
                    self.assertEqual(result.returncode, status, result.stderr)
                    self.assertEqual(result.stderr, "")
                    if status == 17:
                        self.assertEqual(result.stdout, expected)
                    else:
                        self.assertTrue(result.stdout.startswith(expected))
                    self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_mirror_mask(self):
        command = [sys.executable, str(SCRIPTS / "mask-mirror.py")]
        for token in ("tok-a", "a|b", "a[b", "a*b", "a&b", "a\\b", "a%b"):
            with self.subTest(token=token):
                env = dict(os.environ, MIRROR_TOKEN=token)
                mask = subprocess.check_output([*command, "--register"], env=env, text=True)
                self.assertEqual(mask, "::add-mask::" + token.replace("%", "%25") + "\n")
                output = f"ab aab {token}{token}\n{token}".encode() + b"\xff"
                scrubbed = subprocess.check_output(command, env=env, input=output)
                self.assertEqual(scrubbed, b"ab aab ******\n***\xff")

    def test_mirror_multiline_bytes(self):
        command = [sys.executable, str(SCRIPTS / "mask-mirror.py")]
        env = dict(os.environ, MIRROR_TOKEN="tok\r\ntok-a\n \t\nv%1\r")
        mask = subprocess.check_output([*command, "--register"], env=env)
        self.assertEqual(mask, b"::add-mask::tok\n::add-mask::tok-a\n::add-mask::v%251\n")
        data = b"\xfftok-a\x00v%1\r\ntok\xfe"
        self.assertEqual(subprocess.check_output(command, env=env, input=data),
                         b"\xff***\x00***\r\n***\xfe")

    def test_mirror_blank_token(self):
        for token in ("", " \t", "\r\n \n"):
            for flags in ([], ["--register"]):
                with self.subTest(token=token, flags=flags):
                    command = [sys.executable, SCRIPTS / "mask-mirror.py", *flags]
                    result = subprocess.run(command, env=dict(os.environ, MIRROR_TOKEN=token),
                                            input=b"v1", capture_output=True)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, b"")
                    self.assertNotIn(b"v1", result.stderr)


class WorkflowTests(unittest.TestCase):
    top = "permissions:\n  contents: read\n"

    def check(self, source, error=None, name="test.yaml"):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / name).write_text(source, encoding="utf-8")
            result = subprocess.run([sys.executable, SCRIPTS / "check-workflows.py", directory],
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, int(error is not None), result.stderr)
            if error:
                self.assertIn(error, result.stderr)

    def test_permissions(self):
        job = "jobs:\n  build:\n"
        self.check(self.top + job + "    permissions:\n      contents: read\n      actions: none\n")
        self.check(self.top + job + "    permissions: {}\n")
        self.check(self.top * 2 + job, "重复的 permissions")
        self.check("permissions: write-all\n" + self.top + job, "重复的 permissions")
        self.check("permissions:\n  contents: write\n" + job, "顶层 permissions")
        self.check(job + "    permissions: {contents: read}\n", "缺少顶层")
        invalid = [
            ("write-all", "permissions 必须逐项声明"),
            ("{contents: write}", "不允许此权限: contents"),
            ("\n      contents: write", "不允许此权限: contents"),
            ("\n      actions: write", "不允许此权限: actions"),
            ("\n      contents: write\n      contents: read", "权限重复"),
        ]
        for value, reason in invalid:
            with self.subTest(value=value):
                self.check(self.top + job + "    permissions: " + value + "\n", reason)

    def test_issue_write_exception(self):
        notify = self.top + "jobs:\n  notify:\n    permissions:\n      issues: write\n"
        self.check(notify, name="security.yml")
        self.check(notify, "不允许此权限: issues")
        self.check(notify.replace("notify", "build"), "不允许此权限: issues", "security.yml")
        self.check(notify + "      contents: write\n", "不允许此权限: contents", "security.yml")

    def test_flow_and_duplicate_permissions(self):
        job = self.top + "jobs:\n  build:\n"
        self.check("permissions: { 'contents': \"read\" } # top\n")
        self.check(job + "    permissions: {contents: read, actions: none,}\n")
        self.check(job + "    permissions: {contents: read,,}\n", "格式错误")
        self.check(self.top + "jobs:\n  notify:\n    permissions: {issues: write}\n",
                   name="security.yml")
        self.check(job + "    permissions: {contents: read, contents: write}\n", "权限重复")
        self.check(job + "    permissions: {}\n    'permissions': {contents: read}\n",
                   "重复的 permissions")
        self.check("permissions: { contents: read, issues: write }\n", "顶层 permissions")
        for mode in ("read-all", "write-all"):
            with self.subTest(mode=mode):
                self.check("permissions: " + mode + "\n", "permissions 必须逐项声明")
                self.check(job + '    permissions: "' + mode + '"\n', "permissions 必须逐项声明")

    def test_quoted_uses(self):
        steps = self.top + "jobs:\n  build:\n    steps:\n      - 'uses': "
        for quote in ("'", '"'):
            with self.subTest(quote=quote):
                self.check(steps + quote + "owner/action/sub@" + "a" * 40 + quote + " # ok")
                self.check(steps + quote + "owner/action@v1" + quote, "40 位 SHA")
                image = "docker://example.test/tool@sha256:"
                self.check(steps + quote + image + "b" * 64 + quote + " # ok")
                for length in (63, 65):
                    self.check(steps + quote + image + "b" * length + quote, "@sha256:")
        self.check(steps + '"docker://example.test/tool:v1"', "@sha256:")
        self.check(steps + '"Docker://example.test/tool@' + "a" * 40 + '"', "@sha256:")
        self.check(steps + '"Docker://example.test/tool@sha256:' + "a" * 64 + '"')
        self.check(steps + '"https://example.test/tool@' + "a" * 40 + '"', "40 位 SHA")

    def test_pinning_and_triggers(self):
        steps = self.top + "jobs:\n  build:\n    steps:\n      - uses: "
        self.check(steps + "./local")
        self.check(steps + "owner/action@" + "a" * 40)
        self.check(steps + "owner/action@v1", "40 位 SHA")
        self.check("on: [pull_request_target]\n" + self.top, "pull_request_target")
        image = "docker://example.test/tool"
        self.check(steps + "'" + image + "@sha256:" + "a" * 64 + "' # pinned")
        for suffix in (":v1", "@sha256:ab", "@sha256:" + "x" * 64, "@" + "a" * 40):
            with self.subTest(suffix=suffix):
                self.check(steps + image + suffix, "@sha256:")


if __name__ == "__main__":
    unittest.main(verbosity=2)
