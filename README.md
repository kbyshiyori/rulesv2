# rulesv2

Version-controlled build pipeline for personal proxy rule configs. Takes a maintained
upstream ruleset, layers local overrides (回国 domain routing, DNS), and publishes a
ready-to-subscribe routing profile per client.

- **Today:** Clash has three client targets: Hako (iOS/macOS, includes the former
  Muse profile), Verge (Windows), and FlClash (Android). Each uses one configuration
  inside and outside CN; switch its selected exits by location. All three route
  `kbyshiyori.com` and its subdomains (including PiKVM) through `🎯 全球直连`.
- **Sunset:** Clash backcn/cnip and the separate Muse platform. Old filenames are
  compatibility aliases of `clash-hako.yaml`, marked `# SUNSET`. `--profile` is
  deprecated and ignored by the Clash builder. Shadowrocket's backcn/cnip builder
  remains available separately.
- **Planned:** sing-box config for other Android clients (same `rules/` intent, different emitter).

> This repo is worked on mainly by coding agents (Claude / Codex); the owner mainly
> reviews. Read [`AGENTS.md`](AGENTS.md) before making changes. Open tasks in
> [`TODO.md`](TODO.md).

## Legacy direction profiles (Shadowrocket)

Clash uses the client profiles below; these direction terms now apply only to Shadowrocket.

### 回国 / backcn

Egress split for someone **outside** mainland China who wants mainland services to see a
China IP:

| Traffic            | Egress            |
|--------------------|-------------------|
| Mainland-CN dest   | **PROXY** (China node) |
| Everything else    | **DIRECT**        |

In Shadowrocket you pick the China node and set it to *use config*; the `PROXY` policy
follows the selected node, so **the built config carries no node/proxy secrets**.

### 出国 / cnip

For someone **inside** mainland China, mainland destinations stay `DIRECT` and everything
else uses `PROXY` through an overseas node. The explicit `redirect-to-cn` domains also
become `DIRECT` in this direction.

Clash/Hako profiles use a private file Proxy Provider named `private-provider`. Import a
device-specific `private-provider.yaml` containing only `proxies:` into each profile's
Proxy Sources. The public rules files contain no nodes or credentials; devices can share
the same file name while using different WireGuard client keys and addresses.

## Design decisions

- **Base = Johnshall `sr_backcn_ad.conf`.** It is the only maintained upstream with a
  ready 回国 profile *and* ad-block. (GMOogway's repo is modular but has no backcn
  profile — normal-翻墙 oriented — so it is not a drop-in here. Its reject module is a
  candidate future ad source; see TODO.)
- **Ad-block policy:** keep the `_ad` upstream. 境内 ad-block (the `Reject` list) is
  wanted; 境外 ad-block is already handled by NextDNS, so foreign reject entries are
  harmless redundancy.
- **`redirect-to-cn` override.** `GEOIP,CN` mis-routes services hosted on global CDNs
  (Akamai / Tencent EdgeOne overseas) — they resolve to overseas edge IPs and leak to
  DIRECT. So domains in [`rules/redirect-to-cn.list`](rules/redirect-to-cn.list) are
  routed via `🇨🇳 中国代理` in Hako/Verge and `🐟 漏网之鱼` in FlClash.
  Shadowrocket uses `PROXY` in `backcn` and `DIRECT` in `cnip`. (First case: 小红书, diagnosed from a PacketTunnel log on 2026-07-15.)
- **原神 routes by app/process, not by server IP.** Clash Verge Rev uses `YuanShen.exe` →
  `🎮 游戏`. FlClash uses `com.miHoYo.Yuanshen` → `🎮 游戏`, with the other NekoBox Android app
  groups in [`rules/android-apps.list`](rules/android-apps.list).
- **FlClash is one profile, not backcn/cnip.** Groups: `🇨🇦 北美`, `🎯 全球直连` (NekoBox 绕过 apps +
  ACL4SSR GFW/media for the browser), `🎮 游戏` (原神 only), `🔞 18`, `🎬 missav`, `🛡️ 安全浏览`,
  `🐟 漏网之鱼`. Abroad: set `🎯 全球直连=DIRECT`, `🐟 漏网之鱼`=China node, `🎮 游戏`=jpty1-game.
  In CN: set `🎯 全球直连`=overseas node, `🐟 漏网之鱼` / `🎮 游戏`=`DIRECT`.
  Game/company domains have no dedicated FlClash routing or DNS entries.
  DNS is same-side: AliDNS via `🐟 漏网之鱼` / `🛡️ 安全浏览`, foreign
  DoH (`--dns` / Cloudflare) via the other groups, each URL bound with a `#分组` suffix
  (`#🐟 漏网之鱼`, `#🎯 全球直连`, …) so `respect-rules` actually dials through that exit.
  `geolocation-!cn` is not used.
- **Clash Verge Rev is one 6-group profile, not backcn/cnip.** Same location switch as Hako,
  plus Windows `YuanShen.exe` and hoyoverse/mihoyo suffixes on `🎮 游戏`. `📺 YouTube`,
  `🎨 Muse` ([`rules/muse.list`](rules/muse.list)), `🎮 游戏`, `🎯 全球直连` (ACL4SSR
  GFW/media/Telegram), `🇨🇳 中国代理` (`redirect-to-cn` + CN lists + `GEOIP,CN`), `🐟 漏网之鱼`
  (`MATCH` fallback). Abroad: `🎯 全球直连=DIRECT`,
  `🇨🇳 中国代理`=China node, `🐟 漏网之鱼=DIRECT`. In CN: `🎯 全球直连` / `🐟 漏网之鱼`=overseas node,
  `🇨🇳 中国代理=DIRECT`. YouTube and Muse default to `🎯 全球直连`; pick a JP/game node in `🎮 游戏`.
  DNS uses the same group-bound split
  (`redir-host` + `respect-rules`) with each DoH URL bound to the matching group
  (`#📺 YouTube` / `#🎨 Muse` / `#🎮 游戏` / `#🎯 全球直连` / `#🇨🇳 中国代理` / `#🐟 漏网之鱼`).
- **Hako includes Agents in one 5-group profile.** Same location switch as FlClash,
  without Android process groups. `📺 YouTube` (youtube rule-set), `🤖 Agents`
  ([`rules/muse.list`](rules/muse.list): Muse / Meta AI plus Grok Bot via Cursor),
  `🎯 全球直连` (ACL4SSR GFW/media/Telegram),
  `🇨🇳 中国代理` (`redirect-to-cn` + CN lists + `GEOIP,CN`), `🐟 漏网之鱼` (`MATCH` fallback). Abroad: `🎯 全球直连=DIRECT`, `🇨🇳 中国代理`=China node,
  `🐟 漏网之鱼=DIRECT`. In CN: `🎯 全球直连` / `🐟 漏网之鱼`=overseas node, `🇨🇳 中国代理=DIRECT`.
  YouTube and Agents default to `🎯 全球直连`. DNS is the
  FlClash same-side split (`redir-host` + `respect-rules`) with each DoH URL bound to the
  matching group (`#📺 YouTube` / `#🤖 Agents` / `#🎯 全球直连` / `#🇨🇳 中国代理` / `#🐟 漏网之鱼`).
- **China-domain list, inlined.** To make CN traffic route (and resolve) via the node
  instead of relying on `GEOIP,CN` — which forces a local/境外 DNS lookup and re-leaks CDN
  services — the builder inline-expands felixonmars `accelerated-domains.china.conf`
  (~111k domains) as `DOMAIN-SUFFIX,<d>,PROXY`, placed **below the ad `Reject` list** so
  境内 ad-block still wins. Output is ~5.6 MiB; `--china-mode off` disables it. See
  `targets/shadowrocket/README.md` and TODO (rule-set delivery) for the size trade-off.
- **Clash uses MRS providers.** The native Clash app runs inside Apple's memory-limited
  Network Extension, so the Clash profiles consume MetaCubeX CN-domain, CN-IP, and ad
  rule sets in compiled MRS form instead of inlining ~111k text rules.
- **YouTube has an independent selectable exit.** Clash Hako/Verge route the maintained
  YouTube set to `📺 YouTube`, which defaults to `🎯 全球直连` but accepts a dedicated node. Shadowrocket
  references the user's app-global group without defining it in the published conf.
  Node credentials remain local/private.
- **DNS follows the exit direction.** Clash expresses the full split in YAML. Shadowrocket
  applies `dns-server` only to `DIRECT` domains, while `PROXY` domains resolve on the
  selected proxy server; the node-side resolver must therefore match the second column.

  Shadowrocket only:

  | Profile | `DIRECT` DNS | `PROXY` DNS |
  |---------|--------------|-------------|
  | `backcn` | NextDNS | `https://223.5.5.5/dns-query` |
  | `cnip` | `https://223.5.5.5/dns-query` | NextDNS |

## Layout

```
rules/redirect-to-cn.list      # client-agnostic: domains that must exit via the CN node
rules/direct.list              # client-agnostic: optional local DIRECT exceptions
rules/android-apps.list        # Android package -> 🇨🇦 北美 / 🎮 游戏 / 🎯 全球直连
rules/policy-domains.list      # domain -> 18 / missav / 安全浏览 / 北美 / 游戏
rules/global-domains.list      # all Clash clients -> 全球直连 (apex and subdomains)
rules/muse.list                # Agent hosts (Muse / Meta AI + Grok Bot via Cursor) -> 🤖 Agents (Hako) / 🎨 Muse (Verge)
docs/nekobox-route-snapshot.json # observed Android NekoBox rules; source for the lists above
targets/shadowrocket/build.py  # emits the Shadowrocket sr-backcn.conf
targets/clash/build.py         # emits Hako, Clash Verge Rev, and FlClash YAML
targets/sing-box/              # planned Android emitter (stub)
.github/workflows/build.yml    # daily cron + on-push build, publish to GitHub Pages
dist/                          # local build output (gitignored)
```

## Build locally

```sh
python targets/shadowrocket/build.py \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --out dist/shadowrocket/sr-backcn.conf
# add --dns "$NEXTDNS_DOH_URL" to inject NextDNS
# add --upstream-file <path> to build offline from a saved upstream

# Shadowrocket 出国
python targets/shadowrocket/build.py --profile cnip \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --out dist/shadowrocket/sr-cnip.conf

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

CI builds on a daily cron (and on push) and publishes client profiles plus sunset compatibility aliases to **GitHub Pages**:

- `https://kbyshiyori.github.io/rulesv2/sr-backcn.conf`
- `https://kbyshiyori.github.io/rulesv2/sr-cnip.conf`
- `https://kbyshiyori.github.io/rulesv2/clash-hako.yaml`
- `https://kbyshiyori.github.io/rulesv2/clash-verge.yaml`
- `https://kbyshiyori.github.io/rulesv2/flclash.yaml`

Sunset aliases: `clash-backcn.yaml`, `clash-cnip.yaml`, `clash-backcn-muse.yaml`
all serve Hako with a sunset header, preserving existing private subscriptions.

Subscribe the matching client to its URL. For clients using local node providers,
import a device-specific `private-provider.yaml` under **Proxy Sources** and keep it
private. Android, iPhone (Clash/Hako), and MacBook (Hako, including Agents) now have private Cloudflare full-profile subscriptions that
combine each device’s public rules with its cloud-managed node provider. Maintenance
does not depend on iCloud. See [subscriptions/README.md](subscriptions/README.md) for
the endpoint distinction, agent workflow, local credentials, verification and recovery.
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
