# rulesv2

Version-controlled build pipeline for personal proxy rule configs. It turns the
client-agnostic routing intent in `rules/` into a ready-to-subscribe profile per
Clash client and publishes them to GitHub Pages.

- **Clash has three client targets:** Hako (iOS/macOS/visionOS, includes the former
  Muse profile), Verge (Windows), and FlClash (Android). Each uses one configuration
  inside and outside CN; switch its selected exits by location. All three route
  `kbyshiyori.com` and its subdomains (including PiKVM) through `🎯 全球直连`.
- **Planned:** sing-box config for other Android clients (same `rules/` intent, different emitter).

> This repo is worked on mainly by coding agents (Claude / Codex); the owner mainly
> reviews. Read [`AGENTS.md`](AGENTS.md) before making changes. Open tasks in
> [`TODO.md`](TODO.md). Retired lines are recorded in [`docs/history.md`](docs/history.md).

## How the profiles work

Each profile is a single location-switch configuration. Abroad, mainland-CN traffic
exits via the China node and everything else goes direct or via the overseas groups;
inside CN the same groups are flipped. The user selects nodes per group in the
client; **the built config carries no node/proxy secrets**.

Clash profiles use a private file Proxy Provider named `private-provider`. Import a
device-specific `private-provider.yaml` containing only `proxies:` into each profile's
Proxy Sources. The public rules files contain no nodes or credentials; devices can share
the same file name while using different WireGuard client keys and addresses. Six
devices instead receive the assembled profile from the private Cloudflare
subscription Worker — see [subscriptions/README.md](subscriptions/README.md).

## Design decisions

- **`redirect-to-cn` override.** `GEOIP,CN` mis-routes services hosted on global CDNs
  (Akamai / Tencent EdgeOne overseas) — they resolve to overseas edge IPs and leak to
  DIRECT. So domains in [`rules/redirect-to-cn.list`](rules/redirect-to-cn.list) are
  routed via `🇨🇳 中国代理` in Hako/Verge and `🐟 漏网之鱼` in FlClash.
  (First case: 小红书, diagnosed from a PacketTunnel log on 2026-07-15.)
- **原神 routes by app/process, not by server IP.** Clash Verge Rev uses `YuanShen.exe` →
  `🎮 游戏`. FlClash uses `com.miHoYo.Yuanshen` → `🎮 游戏`, with the other NekoBox Android app
  groups in [`rules/android-apps.list`](rules/android-apps.list).
- **FlClash groups:** `🇨🇦 北美`, `🎯 全球直连` (NekoBox 绕过 apps +
  ACL4SSR GFW/media for the browser), `🎮 游戏` (原神 only), `🔞 18`, `🎬 missav`, `🛡️ 安全浏览`,
  `🐟 漏网之鱼`. Abroad: set `🎯 全球直连=DIRECT`, `🐟 漏网之鱼`=China node, `🎮 游戏`=jpty1-game.
  In CN: set `🎯 全球直连`=overseas node, `🐟 漏网之鱼` / `🎮 游戏`=`DIRECT`.
  Game/company domains have no dedicated FlClash routing or DNS entries.
  DNS is same-side: AliDNS via `🐟 漏网之鱼` / `🛡️ 安全浏览`, foreign
  DoH (`--dns` / Cloudflare) via the other groups, each URL bound with a `#分组` suffix
  (`#🐟 漏网之鱼`, `#🎯 全球直连`, …) so `respect-rules` actually dials through that exit.
  `geolocation-!cn` is not used.
- **Clash Verge Rev is one 6-group profile.** Same location switch as Hako,
  plus Windows `YuanShen.exe` and hoyoverse/mihoyo suffixes on `🎮 游戏`. `📺 YouTube`,
  `🎨 Muse` ([`rules/muse.list`](rules/muse.list)), `🎮 游戏`, `🎯 全球直连` (ACL4SSR
  GFW/media/Telegram), `🇨🇳 中国代理` (`redirect-to-cn` + CN lists + `GEOIP,CN`), `🐟 漏网之鱼`
  (`MATCH` fallback). Abroad: `🎯 全球直连=DIRECT`,
  `🇨🇳 中国代理`=China node, `🐟 漏网之鱼=DIRECT`. In CN: `🎯 全球直连` / `🐟 漏网之鱼`=overseas node,
  `🇨🇳 中国代理=DIRECT`. YouTube and Muse default to `🎯 全球直连`; pick a JP/game node in `🎮 游戏`.
  DNS uses the same group-bound split
  (`redir-host` + `respect-rules`) with each DoH URL bound to the matching group
  (`#📺 YouTube` / `#🎨 Muse` / `#🎮 游戏` / `#🎯 全球直连` / `#🇨🇳 中国代理` / `#🐟 漏网之鱼`).
- **Hako is one 5-group profile.** Same location switch as FlClash,
  without Android process groups. `📺 YouTube` (youtube rule-set), `🤖 Agents`
  ([`rules/muse.list`](rules/muse.list): Muse / Meta AI plus Grok Bot via Cursor),
  `🎯 全球直连` (ACL4SSR GFW/media/Telegram),
  `🇨🇳 中国代理` (`redirect-to-cn` + CN lists + `GEOIP,CN`), `🐟 漏网之鱼` (`MATCH` fallback). Abroad: `🎯 全球直连=DIRECT`, `🇨🇳 中国代理`=China node,
  `🐟 漏网之鱼=DIRECT`. In CN: `🎯 全球直连` / `🐟 漏网之鱼`=overseas node, `🇨🇳 中国代理=DIRECT`.
  YouTube and Agents default to `🎯 全球直连`. DNS is the
  FlClash same-side split (`redir-host` + `respect-rules`) with each DoH URL bound to the
  matching group (`#📺 YouTube` / `#🤖 Agents` / `#🎯 全球直连` / `#🇨🇳 中国代理` / `#🐟 漏网之鱼`).
- **Clash uses MRS providers.** The native Clash app runs inside Apple's memory-limited
  Network Extension, so the Clash profiles consume MetaCubeX CN-domain, CN-IP, and ad
  rule sets in compiled MRS form instead of inlining ~111k text rules.
- **YouTube has an independent selectable exit.** Clash Hako/Verge route the maintained
  YouTube set to `📺 YouTube`, which defaults to `🎯 全球直连` but accepts a dedicated node.
  Node credentials remain local/private.
- **DNS follows the exit.** Each DoH URL is bound to the group it must dial through
  (the `#分组` suffix above), so resolution never leaks across the split.

## Layout

```
rules/redirect-to-cn.list      # client-agnostic: domains that must exit via the CN node
rules/direct.list              # client-agnostic: optional local DIRECT exceptions
rules/android-apps.list        # Android package -> 🇨🇦 北美 / 🎮 游戏 / 🎯 全球直连
rules/policy-domains.list      # domain -> 18 / missav / 安全浏览 / 北美 / 游戏
rules/global-domains.list      # all Clash clients -> 全球直连 (apex and subdomains)
rules/muse.list                # Agent hosts (Muse / Meta AI + Grok Bot via Cursor) -> 🤖 Agents (Hako) / 🎨 Muse (Verge)
docs/nekobox-route-snapshot.json # observed Android NekoBox rules; source for the lists above
docs/history.md                # retired lines — the only place they are recorded
targets/clash/build.py         # emits Hako, Clash Verge Rev, and FlClash YAML
targets/sing-box/              # planned Android emitter (stub)
.github/workflows/build.yml    # daily cron + on-push build, publish to GitHub Pages
dist/                          # local build output (gitignored)
```

## Build locally

```sh
# Hako: one configuration for both locations, includes Agents
python targets/clash/build.py --platform hako \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --out dist/clash/clash-hako.yaml

# Clash Verge Rev: one profile; switch 🎯 全球直连 / 🇨🇳 中国代理 / 🐟 漏网之鱼 by location
python targets/clash/build.py --platform verge \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --muse-rules rules/muse.list \
  --policy-domains rules/policy-domains.list \
  --out dist/clash/clash-verge.yaml

# FlClash Android: one profile; switch 🎯 全球直连 / 🐟 漏网之鱼 by location
python targets/clash/build.py --platform flclash \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --android-apps rules/android-apps.list \
  --policy-domains rules/policy-domains.list \
  --out dist/clash/flclash.yaml

# add --dns "$NEXTDNS_DOH_URL" for the foreign-side DoH (else Cloudflare)
```

## Delivery

CI builds on a daily cron (and on push) and publishes the three client profiles to **GitHub Pages**:

- `https://kbyshiyori.github.io/rulesv2/clash-hako.yaml`
- `https://kbyshiyori.github.io/rulesv2/clash-verge.yaml`
- `https://kbyshiyori.github.io/rulesv2/flclash.yaml`

Subscribe the matching client to its URL. For clients using local node providers,
import a device-specific `private-provider.yaml` under **Proxy Sources** and keep it
private. All six devices (Android, iPhone, MacBook, iMac, Windows, AVP) have private
Cloudflare full-profile subscriptions that combine each device's public rules with
its cloud-managed node provider. Maintenance does not depend on iCloud. See
[subscriptions/README.md](subscriptions/README.md) for the endpoint distinction,
agent workflow, local credentials, verification and recovery.
Pages gives auto-TLS + CDN and no server to run. The Pages site is public, so the published
config — **including the injected `NEXTDNS_DOH_URL`** — is public by design (see below).

## Secrets

The source tree is secret-free. The one build input is a GitHub Actions repo secret (name
mirrors [`.env.example`](.env.example)):

- `NEXTDNS_DOH_URL` — 境外 DNS DoH URL (embeds a NextDNS config id). It is injected into
  the built config at build time. Since the built config is served publicly on Pages, this
  URL is **public by design** — accepted because it only selects an ad-block config; a
  stranger using it just shares this config's blocklists and counts against its NextDNS
  query quota. Rotate the config id if that ever becomes a problem. Keep the URL out of the
  *source tree* regardless; set it only as the Actions secret.

The Pages rule profiles are intentionally public. Private device nodes are delivered
separately through an authenticated Worker; its URLs and API credentials never belong
in the public source tree. See [the private subscription guide](subscriptions/README.md).
