# targets/clash

Emits one mihomo YAML profile per client, used both inside and outside mainland China:

| `--platform` | Published file | Groups |
| --- | --- | --- |
| `hako` (default) | `clash-hako.yaml` | YouTube / Agents / 全球直连 / 中国代理 / 漏网之鱼 |
| `verge` | `clash-verge.yaml` | Hako groups (agent group as Muse) plus 游戏 for Windows |
| `flclash` | `flclash.yaml` | Android application and domain policy groups |

Muse's former five-group profile is now Hako. In Hako the service group is
`🤖 Agents`, with domains from `rules/muse.list` (Muse / Meta AI plus Grok Bot
via Cursor); Verge keeps the same domains as `🎨 Muse`. `muse` is no longer a
platform value.
All profiles use `redir-host`, `respect-rules`, and group-bound DNS resolvers.
MetaCubeX MRS CN-domain, CN-IP, ads and YouTube sets are combined with ACL4SSR providers.

### Sunset compatibility

The old Hako backcn/cnip split is **SUNSET**. `--profile backcn` and `--profile cnip`
are accepted with a warning and produce the same client configuration. Change group
selections when moving between CN and abroad; do not change configuration files.

`clash-backcn.yaml`, `clash-cnip.yaml`, and `clash-backcn-muse.yaml` remain published
as aliases of `clash-hako.yaml`, each with a `# SUNSET` header. They no longer carry
separate routing behavior. Existing iPhone/MacBook private subscriptions continue to
work through these aliases without a Worker deployment. New subscriptions should
use `clash-hako.yaml`. Shadowrocket's separate builder remains unchanged.

## Private node setup

Published profiles contain no node or credential. They declare a file Proxy Source named
`private-provider`, with a core-managed path `./providers/private-provider.yaml`. On each
device, import a private YAML file named `private-provider.yaml` into that profile's
**Proxy Sources** → **private-provider** → **Source: file** → **Choose File**. Hako copies
the selected file into the profile's protected resource store; the original path is not
used at runtime. Re-import the file if its contents change. Select groups list
`DIRECT` / fallback groups plus provider nodes; no node credentials are embedded.

The private file must contain only a `proxies:` list, not `rules:` or `proxy-groups:`.
Each device can use the same file name with its own keys and addresses. Keep it private.

All three clients read `rules/global-domains.list`. `kbyshiyori.com` and every subdomain,
including `pikvm.kbyshiyori.com`, route through `🎯 全球直连` before app rules and CN
rules. DNS uses the foreign resolver bound to that group. The former PiKVM fixed
DIRECT / system DNS exceptions are removed when covered by this list.
Use `--global-domains <path>` to supply another suffix list.

## Clash Verge Rev on Windows

One published file, not backcn/cnip. Same location-switch idea as Hako/FlClash, with
Windows process matching for 原神. Group names follow ACL4SSR (emoji + label).

| Group | What it matches | Typical pick |
|-------|-----------------|--------------|
| `📺 YouTube` | MetaCubeX `youtube` rule-set | inherit `🎯 全球直连`, or a dedicated node |
| `🎨 Muse` | `rules/muse.list` (`muse.ai` + Meta AI hosts) | inherit `🎯 全球直连`, or a dedicated node |
| `🎮 游戏` | `YuanShen.exe` **and** hoyoverse/mihoyo suffixes from `policy-domains.list` | JP/game node |
| `🎯 全球直连` | ACL4SSR `ProxyGFWlist` / `ProxyMedia` / `Telegram` (non-CN) | `DIRECT` when abroad; an overseas node when in CN |
| `🇨🇳 中国代理` | `redirect-to-cn`, ACL4SSR China domain/IP, MetaCubeX `cn`, `GEOIP,CN` | China node when abroad; `DIRECT` when in CN |
| `🐟 漏网之鱼` | `MATCH` fallback | `DIRECT` when abroad; an overseas node when in CN |

YouTube and Muse default to `🎯 全球直连` so a location switch cascades; pick a node in
those groups only when they need a different exit. `🎮 游戏` is independent (like FlClash):
it does not inherit `🎯 全球直连`. Ads still `REJECT`. LAN / `direct.list` stay `DIRECT`.
`geolocation-!cn` is not used. Verge does not emit FlClash's 18 / missav / 北美 / 安全浏览
groups; only the `🎮 游戏` suffixes are taken from `policy-domains.list`. Unlike FlClash,
`🐟 漏网之鱼` is only unmatched traffic — CN lists already went to `🇨🇳 中国代理` — so in CN it
uses an overseas node, while FlClash uses `DIRECT`.

DNS uses `redir-host` + `respect-rules`, with each DoH URL bound to its routing group
(`https://…#📺 YouTube`, `#🎨 Muse`, `#🎮 游戏`, `#🎯 全球直连`, `#🇨🇳 中国代理`, default
`#🐟 漏网之鱼`). AliDNS for CN-side names, `--dns` / Cloudflare for foreign-side names. A
bare `https://1.1.1.1/dns-query` would itself match `MATCH,🐟 漏网之鱼`, so the `#group`
suffix is what actually sends that query through the intended exit. Node hostnames still
use `system`.

The public profile contains rules, groups, DNS settings and a reference to the private
provider, but no node credentials. On Windows, save a `proxies:`-only
`private-provider.yaml` at
`%APPDATA%\io.github.clash-verge-rev.clash-verge-rev\providers\private-provider.yaml`
(create the `providers` folder if necessary). This is relative to mihomo's application
home, not to the downloaded profile file. Keep it private. Then import
`https://kbyshiyori.github.io/rulesv2/clash-verge.yaml`, select **Rule** mode, and pick
nodes in the groups above. Use Clash Verge Rev's **TUN** mode so Windows game traffic,
including UDP, enters mihomo; system proxy alone may not capture the game. Choose a node
that supports UDP when routing the game through it. If the process is not shown as
`YuanShen.exe` in Verge's connections view, update the rule to the actual executable name.

The private provider can be the same *format* used on iOS, while each device keeps its
own node credentials. A remote node subscription in Verge is a separate main profile;
this rules profile instead reads a local file provider so changing nodes does not require
publishing them in the rules repo.

原神 routing is app/process-based rather than tied to server IPs. This repository encodes
Windows as `YuanShen.exe` → `🎮 游戏` in the Verge profile, and Android as
`com.miHoYo.Yuanshen` → `🎮 游戏` in the FlClash profile. Game websites (hoyoverse/mihoyo)
use the same group via domain suffixes on Verge only. FlClash omits those suffixes
from routing and DNS policies, allowing them to follow the normal rules and fallback.

## FlClash on Android

One published file, not backcn/cnip. Location is a group selection, not a second
subscription.

| Group | What it matches | Typical pick |
|-------|-----------------|--------------|
| `🔞 18` | `18comic.vip`, `hanime1.me` | US/PayPal node |
| `🎬 missav` | `missav.ai`, `missav.ws` | JP/game node |
| `🛡️ 安全浏览` | `browsercrp.vivo.com.cn` | usually `DIRECT` |
| `🎮 游戏` | 原神 app only (`com.miHoYo.Yuanshen`) | `DIRECT` when in CN; jpty1-game abroad (JP exit, lower latency to 国服 than naked JP) |
| `🇨🇦 北美` | US banks, YouTube **app**, Muse, work/login apps (Authenticator, Okta Verify, Outlook, Slack, Zoom), plus matching suffixes (banks, Slack, Okta, Zoom, Entra/Outlook login hosts) | CA/PayPal node |
| `🎯 全球直连` | the NekoBox 绕过 apps (minus YouTube/T-Life/Muse/work-login apps), Tailscale (`com.tailscale.ipn` plus `tailscale.com` / `tailscale.io`), Claude (`com.anthropic.claude` plus `claude.ai` / `anthropic.com` / `claudeusercontent.com`), Grok (`ai.x.grok` plus `grok.com` / `x.ai`), Bitwarden (`com.x8bit.bitwarden` plus `bitwarden.com` / `bitwarden.net` / `bitwarden.eu` / `vault.kbyshiyori.com`), iCloud suffixes (`icloud.com`, `icloud-content.com`, CloudKit, `me.com` / `mac.com`, Private Relay), **and** ACL4SSR `ProxyGFWlist` / `ProxyMedia` / `Telegram` for the browser | `DIRECT` when abroad; an overseas node when in CN |
| `🐟 漏网之鱼` | CN lists, `redirect-to-cn`, `GEOIP,CN`, unmatched `MATCH` | China node when abroad; `DIRECT` when in CN |

Rules are emitted in that order, so domain groups win over app groups. YouTube **app** still beats the later YouTube rule-set.
`18` and `missav` stay as their own groups. `com.follow.clash` is always `DIRECT`.
Apps are `PROCESS-NAME` so they do not depend on foreign IP; ACL4SSR lists are for the
browser. `geolocation-!cn` is not used.

DNS uses `redir-host` + `respect-rules`, with each DoH URL bound to its routing group
(`https://…#🇨🇦 北美`, `#🎯 全球直连`, `#🐟 漏网之鱼`, …). AliDNS
(`https://223.5.5.5/dns-query`) for CN-side names (`🐟 漏网之鱼`, `🛡️ 安全浏览`, CN
rule-sets, `redirect-to-cn`) and `--dns` (Cloudflare if unset) for foreign-side names
(`🎯 全球直连`, `🔞 18`, `🎬 missav`, `🇨🇦 北美`, GFW/media/Telegram/YouTube).
`🎮 游戏` uses the same location switch as `🐟 漏网之鱼`: `DIRECT` in CN, a node abroad.
Game/company domains have no dedicated routing or DNS entries in FlClash; unmatched
names use AliDNS via `🐟 漏网之鱼`. Node hostnames still use `system`. Inner DNS has no
`PROCESS-NAME`, so 北美 company suffixes live in `policy-domains.list`. YouTube
**app** traffic stays `🇨🇦 北美`; YouTube **DNS** follows the youtube rule-set
(`🎯 全球直连`) — both foreign. Slack / Okta / Zoom / Outlook / Entra suffixes
share `🇨🇦 北美` with the apps so a browser SSO hop does not fall through to
`🎯 全球直连` or `MATCH`. Tailscale control-plane suffixes share `🎯 全球直连`
with the app, as do Claude (`claude.ai`, `anthropic.com`, `claudeusercontent.com`),
Grok (`grok.com`, `x.ai`), and Bitwarden (`bitwarden.com`, `bitwarden.net`,
`bitwarden.eu`, plus the self-hosted `vault.kbyshiyori.com`). International iCloud suffixes share that group too.
ChatGPT (`com.openai.chatgpt`), Edge (`com.microsoft.emmx`), and Chrome
(`com.android.chrome`) also use `🎯 全球直连`. ChatGPT's `openai.com` /
`chatgpt.com`, static/content domains, legacy `openai.auth0.com`, and login
challenge / WorkOS hosts in `policy-domains.list` use that group for both routing
and DNS. This covers browser login and the `android.chat.openai.com` callback.
Edge and Chrome only add package rules; existing destination rules retain priority.
`ts.net` MagicDNS has no routing rule and uses `system` DNS
(`+.ts.net`, same idea as `+.lan` / `+.local`) so unmatched names do not fall
through to AliDNS / `🐟 漏网之鱼`. Do not set `direct-nameserver: system` or DIRECT groups
would leak to the ISP resolver.

Import `https://kbyshiyori.github.io/rulesv2/flclash.yaml`, **Rule** mode, enable process
lookup (查找进程), install `private-provider.yaml` into `private-provider`. Access-control
app lists are VPN membership only; they do not replace these `PROCESS-NAME` rules.

### Inspect FlClash through ADB

On the tested Android FlClash installation, mihomo's local controller listens on
`127.0.0.1:9090`. Check the port first; it can differ on another installation. Forward
it to a local port on the computer, then read the controller API:

```sh
adb devices
adb shell dumpsys connectivity | rg 'VPN CONNECTED extra: VPN:com.follow.clash'
adb shell ss -ltn 2>/dev/null | rg '127\.0\.0\.1:9090'
adb forward tcp:19090 tcp:9090
curl -sS http://127.0.0.1:19090/version
```

`/connections` contains **current** connections. Start the app being diagnosed while
this command runs to catch short-lived connections. This prints only the process,
destination, matched rule, selected outbound chain, and byte counts:

```sh
python3.12 - <<'PY'
import json
import time
import urllib.request

seen = set()
for _ in range(60):
    data = json.load(urllib.request.urlopen(
        "http://127.0.0.1:19090/connections", timeout=2
    ))
    for connection in data["connections"]:
        metadata = connection["metadata"]
        if metadata.get("process") != "com.miHoYo.Yuanshen":
            continue
        if connection["id"] in seen:
            continue
        seen.add(connection["id"])
        print({
            "network": metadata.get("network"),
            "host": metadata.get("host"),
            "ip": metadata.get("destinationIP"),
            "port": metadata.get("destinationPort"),
            "rule": connection.get("rule"),
            "chains": connection.get("chains"),
            "upload": connection.get("upload"),
            "download": connection.get("download"),
        }, flush=True)
    time.sleep(0.5)
PY
```

`/dns/query` tests the DNS policy actually loaded in the running core. A failed query's
raw error can include a private DoH URL, so print only its status and whether it timed
out:

```sh
python3.12 - <<'PY'
import json
import urllib.error
import urllib.request

for name in ("dispatchcnglobal.yuanshen.com", "www.baidu.com"):
    url = "http://127.0.0.1:19090/dns/query?name=" + name + "&type=A"
    try:
        answer = json.load(urllib.request.urlopen(url, timeout=8))
        print(name, "OK", [item["data"] for item in answer.get("Answer", [])])
    except urllib.error.HTTPError as error:
        message = error.read().decode("utf-8", errors="replace")
        print(name, "HTTP", error.code,
              "timeout" if "deadline exceeded" in message else "query failed")
PY
```

This is the mihomo controller API, not Android `logcat`. The FlClash UI's
**Tools → Requests** shows recent request history; **Tools → Connections** shows
currently open connections and their process, rule, and outbound chain. Android game
errors can also be checked with a targeted `adb logcat` filter:

```sh
adb shell logcat -d -t 5000 |
  rg 'E Unity.*(UnknownHostException|ConnectException|SocketTimeoutException)' |
  cut -c1-240
```

Raw game telemetry may contain account tokens. Review and redact any output before
sharing it. Remove the forwarding rule when finished:

```sh
adb forward --remove tcp:19090
```

## Hako on iOS / macOS (5 groups, includes Agents)

One published file, not backcn/cnip. Same location-switch idea as FlClash, without Android
process groups or the extra 18 / missav / 北美 / 游戏 / 安全浏览 selectors. Group names
follow ACL4SSR (emoji + label).

| Group | What it matches | Typical pick |
|-------|-----------------|--------------|
| `📺 YouTube` | MetaCubeX `youtube` rule-set | inherit `🎯 全球直连`, or a dedicated node |
| `🤖 Agents` | `rules/muse.list` (`muse.ai` + Meta AI hosts, plus Grok Bot via `cursor.com` / `cursor.sh`) | inherit `🎯 全球直连`, or a dedicated node |
| `🎯 全球直连` | ACL4SSR `ProxyGFWlist` / `ProxyMedia` / `Telegram` (non-CN) | `DIRECT` when abroad; an overseas node when in CN |
| `🇨🇳 中国代理` | `redirect-to-cn`, ACL4SSR China domain/IP, MetaCubeX `cn`, `GEOIP,CN` | China node when abroad; `DIRECT` when in CN |
| `🐟 漏网之鱼` | `MATCH` fallback: anything that did not hit YouTube, Agents, ads, LAN, `🎯 全球直连`, or `🇨🇳 中国代理` | `DIRECT` when abroad; an overseas node when in CN |

YouTube and Agents default to `🎯 全球直连` so a location switch cascades; pick a node in
those groups only when they need a different exit. Ads still `REJECT`. LAN / `direct.list`
stay `DIRECT`. `geolocation-!cn` is not used. Unlike FlClash, `🇨🇳 中国代理` already owns CN
lists, so in CN `🐟 漏网之鱼` is the overseas fallback, not `DIRECT`.

DNS uses `redir-host` + `respect-rules`, with each DoH URL bound to its routing group
(`https://…#📺 YouTube`, `#🤖 Agents`, `#🎯 全球直连`, `#🇨🇳 中国代理`, default `#🐟 漏网之鱼`).
AliDNS for CN-side names, `--dns` / Cloudflare for foreign-side names. A bare
`https://1.1.1.1/dns-query` would itself match `MATCH,🐟 漏网之鱼`, so the `#group` suffix
is what actually sends that query through the intended exit. Node hostnames still use `system`.
Proxy-provider health checks use `https://captive.apple.com`.

Import `https://kbyshiyori.github.io/rulesv2/clash-hako.yaml`, **Rule** mode, install
`private-provider.yaml` into `private-provider`.

## Build

```sh
python build.py --platform hako \
  --rules ../../rules/redirect-to-cn.list \
  --direct-rules ../../rules/direct.list \
  --out ../../dist/clash/clash-hako.yaml

python build.py --platform verge \
  --rules ../../rules/redirect-to-cn.list \
  --direct-rules ../../rules/direct.list \
  --muse-rules ../../rules/muse.list \
  --policy-domains ../../rules/policy-domains.list \
  --out ../../dist/clash/clash-verge.yaml

python build.py --platform flclash \
  --rules ../../rules/redirect-to-cn.list \
  --direct-rules ../../rules/direct.list \
  --android-apps ../../rules/android-apps.list \
  --policy-domains ../../rules/policy-domains.list \
  --out ../../dist/clash/flclash.yaml

```

Pass `--dns "$NEXTDNS_DOH_URL"` for Hako/Verge/FlClash to use the same foreign resolver as
the Shadowrocket profiles. Without it, those builders use Cloudflare DoH. CN names use
`https://223.5.5.5/dns-query`. All three clients dial each resolver through the matching group.
