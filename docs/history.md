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
- **Proxy groups flattened (2026-12-01, later the same day).** Select groups no
  longer contain other groups: `📺 YouTube` / agent groups previously led with
  `🎯 全球直连` and ended with `🐟 漏网之鱼`, and `🎯 全球直连` / `🇨🇳 中国代理` /
  the FlClash groups ended with `🐟 漏网之鱼`, so a location switch cascaded.
  Every select group now offers `DIRECT` plus the provider's nodes and is
  picked independently (`🐟 漏网之鱼` keeps `DIRECT` / `REJECT`).
