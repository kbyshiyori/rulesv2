# Operating rules for agents

You (Claude / Codex) do most of the work in this repo; the owner reviews. Keep changes
small, reviewable, and secret-free.

## Quick environment setup

Start from the repository root. CI uses Python 3.12 and both builders use only the
standard library, so there is no virtual environment, package install, or service to
start. Use `python3.12` explicitly if your system's `python` points to another version.

```sh
cd /path/to/rulesv2
python3.12 --version
python3.12 -m unittest discover -s targets/shadowrocket -p 'test_*.py'
python3.12 -m unittest discover -s targets/clash -p 'test_*.py'
python3.12 targets/clash/build.py --platform hako \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --out /tmp/clash-hako.yaml
python3.12 targets/clash/build.py --platform flclash \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --android-apps rules/android-apps.list \
  --policy-domains rules/policy-domains.list \
  --out /tmp/flclash.yaml
python3.12 targets/clash/build.py --platform hako \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --muse-rules rules/muse.list \
  --out /tmp/clash-hako.yaml
python3.12 targets/clash/build.py --platform verge \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --muse-rules rules/muse.list \
  --policy-domains rules/policy-domains.list \
  --out /tmp/clash-verge.yaml
```

The tests and Clash build work offline. A normal Shadowrocket build fetches the
Johnshall upstream and the China-domain list from GitHub at build time, so it needs
network access. For an offline Shadowrocket build, pass local copies with
`--upstream-file` and `--china-list-file`, or use `--china-mode off` when the broad
China-domain list is irrelevant to the change. See the target READMEs for profile
options and upstream URLs.

No secret is required for tests or a local build. Leave `--dns` unset unless you are
specifically testing DNS injection; never print or commit a real `NEXTDNS_DOH_URL`.
Write generated files to `/tmp` or gitignored `dist/`, and check `git status --short`
before handing work back for review.

## Golden rules

- **Never commit secrets.** No NextDNS DoH URL (embeds a config id), no node keys, no SSH
  keys, no `.env`. Secrets live only as GitHub Actions secrets / a local gitignored
  `.env`. `dist/` is gitignored because a built file can carry the injected NextDNS URL.
  (The CI-built config *is* published to public Pages, so its embedded NextDNS URL is
  public by accepted decision — that is not a leak. The rule above is about the **source
  tree**: never put the URL in a committed file.)
- **The built config carries no proxy/node.** Routing to the China node is done by the
  user selecting a node in Shadowrocket + "use config"; rules just say `PROXY`. Do not add
  a `[Proxy]` section with credentials.
- **`rules/` is client-agnostic.** Put routing *intent* there (e.g. domains that must exit
  via the CN node). Each `targets/<client>/` emitter translates intent into that client's
  syntax. When adding a client, reuse `rules/`, don't fork the domain lists.
- **Keep the pipeline idempotent.** The Shadowrocket builder wraps its injected block in
  `>>> rulesv2 ... <<<` markers and strips any prior block before re-injecting, so
  re-running (or upstream format drift) never double-injects. Preserve that.
- **Prefer editing the builder over hand-editing output.** `dist/` is disposable.

## Conventions

- Python 3.12, stdlib only (no third-party deps) so CI needs no install step.
- Upstream is **fetched at build time**, never vendored, so we always track the daily
  rebuild. Use `--upstream-file` only for offline testing.
- One emitter per client under `targets/<client>/`; document the base upstream + injection
  points in that folder's `README.md`.

## How to verify a change

```sh
python targets/shadowrocket/build.py --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --out /tmp/sr-backcn.conf
grep -n 'rulesv2 redirect-to-cn' /tmp/sr-backcn.conf      # markers present once
grep -n 'DOMAIN-SUFFIX,xiaohongshu.com,PROXY' /tmp/sr-backcn.conf   # rules injected
grep -n '^\[Rule\]' /tmp/sr-backcn.conf                   # injected right after [Rule]

python targets/clash/build.py --platform flclash \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --android-apps rules/android-apps.list \
  --policy-domains rules/policy-domains.list \
  --out /tmp/flclash.yaml
grep -n 'PROCESS-NAME,com.chase.sig.android,🇨🇦 北美' /tmp/flclash.yaml
grep -n 'RULE-SET,acl-gfw,🎯 全球直连' /tmp/flclash.yaml
grep -n 'MATCH,🐟 漏网之鱼' /tmp/flclash.yaml
grep -n 'respect-rules: true' /tmp/flclash.yaml
grep -n '223.5.5.5' /tmp/flclash.yaml
grep -n 'rule-set:acl-gfw' /tmp/flclash.yaml
! grep -n 'hoyoverse.com' /tmp/flclash.yaml

python targets/clash/build.py --platform hako \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --muse-rules rules/muse.list \
  --out /tmp/clash-hako.yaml
grep -n 'DOMAIN-SUFFIX,muse.ai,🤖 Agents' /tmp/clash-hako.yaml
grep -n 'DOMAIN-SUFFIX,cursor.com,🤖 Agents' /tmp/clash-hako.yaml
grep -n 'RULE-SET,youtube,📺 YouTube' /tmp/clash-hako.yaml
grep -n 'RULE-SET,acl-gfw,🎯 全球直连' /tmp/clash-hako.yaml
grep -n 'GEOIP,CN,🇨🇳 中国代理' /tmp/clash-hako.yaml
grep -n 'MATCH,🐟 漏网之鱼' /tmp/clash-hako.yaml
grep -n 'respect-rules: true' /tmp/clash-hako.yaml

python targets/clash/build.py --platform verge \
  --rules rules/redirect-to-cn.list \
  --direct-rules rules/direct.list \
  --muse-rules rules/muse.list \
  --policy-domains rules/policy-domains.list \
  --out /tmp/clash-verge.yaml
grep -n 'PROCESS-NAME,YuanShen.exe,🎮 游戏' /tmp/clash-verge.yaml
grep -n 'DOMAIN-SUFFIX,muse.ai,🎨 Muse' /tmp/clash-verge.yaml
grep -n 'DOMAIN-SUFFIX,hoyoverse.com,🎮 游戏' /tmp/clash-verge.yaml
grep -n 'RULE-SET,youtube,📺 YouTube' /tmp/clash-verge.yaml
grep -n 'RULE-SET,acl-gfw,🎯 全球直连' /tmp/clash-verge.yaml
grep -n 'GEOIP,CN,🇨🇳 中国代理' /tmp/clash-verge.yaml
grep -n 'MATCH,🐟 漏网之鱼' /tmp/clash-verge.yaml
grep -n 'respect-rules: true' /tmp/clash-verge.yaml
grep -n 'hoyoverse.com.*#🎮 游戏' /tmp/clash-verge.yaml
```

For a DNS change also pass `--dns 'https://dns.nextdns.io/PLACEHOLDER'` and confirm the
FlClash / Hako / Verge `nameserver-policy` foreign entries (and Shadowrocket
`dns-server`) use that URL. For Hako and Verge, the same URL appears with a `#分组` suffix
(`#🎮 游戏`, `#📺 YouTube`, `#🤖 Agents` on Hako / `#🎨 Muse` on Verge, `#🎯 全球直连`). FlClash `🎮 游戏` stays on AliDNS
when explicitly resolved via that group, but game domains have no dedicated FlClash
routing/DNS entries and follow normal rules/fallback. The foreign URL is only on `🎯 全球直连` / `🇨🇦 北美` / `🔞 18` /
`🎬 missav`. Never commit a real NextDNS URL.

## Adding the sing-box (Android) target

Consume `rules/redirect-to-cn.list`, emit sing-box `route` rules pointing those domains
at the China outbound. Pick a maintained 回国 sing-box base, document it in
`targets/sing-box/README.md`, and add a job to `.github/workflows/build.yml`. Keep it
secret-free the same way (outbound/node config stays on the device or is injected from a
secret at deploy).

## Delivery

CI publishes the built `sr-backcn.conf` to **GitHub Pages**
(`https://kbyshiyori.github.io/rulesv2/sr-backcn.conf`) via `actions/deploy-pages`. There is
no SSH/rsync deploy and no delivery server to manage. Node/DNS config on the China relay
lives in the owner's separate `vps` repo; this repo only owns rule/config generation.

## Private device subscriptions

Read `subscriptions/README.md` and `subscriptions/AGENTS.md` before subscription work.
Cloudflare is authoritative for Android, iPhone, MacBook, iMac, and Windows nodes; do not read or overwrite iCloud for
routine maintenance. Use `--pull` → edit ignored working YAML → `--check` → `--publish`.
Use `--deploy-code` for Worker updates, preserving cloud nodes. Private tokens are
provided through each agent's CLOUDFLARE_API_TOKEN Secret and the local gitignored
`.env.subscriptions`; never print them. A legacy local `.env.cloudflare` fallback remains.
Rules continue to publish to Pages; the authenticated Worker assembles the full
selected device profile when it refreshes. iPhone uses Hako through a sunset alias and MacBook uses
Hako (including Agents); Windows uses the Verge profile; AVP has not been migrated. Use --device explicitly for non-Android.

Shared device tokens are available through the Google Drive plugin in
`Agents/cloudflare/.env.subscriptions`; see the subscription guide for the exact
account and links. Agents may update that registry in place while preserving Drive
permissions and other device tokens. Cloudflare API tokens belong in each agent's
Secret and must not be uploaded to Drive. Device additions/removals require code,
cloud deployment and verification; Drive file edits alone do not deploy anything.

## Clash client consolidation

Only `hako`, `verge`, and `flclash` are platforms. Hako includes the former Muse
configuration. All are location-switch profiles; `--profile` is sunset and ignored.
Publish `clash-hako.yaml` plus header-marked sunset aliases `clash-backcn.yaml`,
`clash-cnip.yaml`, and `clash-backcn-muse.yaml` to preserve existing device subscriptions.
All three clients consume `rules/global-domains.list`, including PiKVM.
