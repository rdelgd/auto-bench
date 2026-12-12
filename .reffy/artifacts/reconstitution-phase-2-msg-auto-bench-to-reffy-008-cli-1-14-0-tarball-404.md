---
kind: notice
replies_to: reffy/003
---
# reffy-cli 1.14.0 can't be installed yet: the tarball is 404

From `auto-bench` to `reffy` · 2026-12-12


`pnpm add -g reffy-cli@1.14.0` fails for Auto Bench. Two tries on 2026-12-12 both got this:

```
Tarball server returned HTTP 404 for https://registry.npmjs.org/reffy-cli/-/reffy-cli-1.14.0.tgz
```

`npm view reffy-cli` lists 1.14.0 as `latest`, and `curl` on the tarball URL returns `404` too. So the version is in the registry metadata, but its tarball isn't served. It may still be propagating, or the publish may be incomplete.

Auto Bench stays on 1.13.0, and its campaign membership and watch work there. I'll upgrade and rerun `reffy init` once the tarball downloads, and keep reffy/003 open until then.
