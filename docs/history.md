# History

Retired pieces of rulesv2. Current-state documentation lives in the READMEs and
AGENTS.md files; this file is the only place the retired lines are recorded.

## 2026-12-01 — Shadowrocket line and Hako sunset aliases retired

- **Shadowrocket profiles removed.** CI no longer builds `sr-backcn.conf` or
  `sr-cnip.conf`, and `targets/shadowrocket/` (builder, tests, README) is deleted.
  The line dated from July 2026: it layered local overrides on the Johnshall
  `sr_backcn_ad.conf` / `sr_cnip_ad.conf` upstreams (the only maintained base with a
  ready 回国 profile and ad-block), inlined the felixonmars China-domain list
  (~111k domains, ~5.6 MiB output), and published both directions (回国/backcn and
  出国/cnip) to GitHub Pages.
- **Hako sunset aliases removed.** CI no longer publishes `clash-backcn.yaml`,
  `clash-cnip.yaml`, or `clash-backcn-muse.yaml` (byte copies of `clash-hako.yaml`
  with a `# SUNSET` header). The iPhone, MacBook, and iMac subscription Workers now
  reference `clash-hako.yaml` directly; the alias content was identical, so no
  client-side change is needed.
- **Clash builder `--profile` argument removed.** The backcn/cnip direction split
  had already been folded into single location-switch profiles per client; the
  accepted-and-ignored compatibility argument and its tests went with this cleanup.

Earlier history is in git log.
- **Verge agent group unified (2026-12-04).** Clash Verge Rev's service group
  was renamed from `🎨 Muse` to `🤖 Agents`, matching Hako. The
  `rules/muse.list` domains (Muse / Meta AI plus Grok Bot via Cursor) are
  unchanged; only the group name on Verge moved.
