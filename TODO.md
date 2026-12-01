# TODO

## Next up

- [ ] **Make the repo public + enable Pages.** Settings → General → make public. The
      workflow uses `actions/configure-pages@v5` with `enablement: true`, so the first run
      after going public turns Pages on (Source: GitHub Actions) automatically — no manual
      Pages setting needed. If enablement is ever blocked, set Settings → Pages → Source:
      GitHub Actions by hand.
- [x] **Set GitHub Actions secret** — done 2026-07-15: `NEXTDNS_DOH_URL`. (The former
      `YYZ_*` SSH/rsync secrets are no longer used and can be deleted from repo settings.)

## Backlog

- [ ] **sing-box (Android) target.** New emitter under `targets/sing-box/` consuming
      `rules/redirect-to-cn.list`; pick a maintained sing-box base; add a CI job.
- [ ] **Grow `redirect-to-cn.list`** as more CN services leak via overseas CDN (diagnose
      from PacketTunnel logs, same method as 小红书).
- [x] **Build native Clash profiles** (Hako / Verge / FlClash) using iOS-friendly MRS
      providers and a local-only private provider.
- [x] **FlClash Android profile** — one YAML, NekoBox app groups, ACL4SSR foreign/CN
      lists, same-side DNS (`redir-host` + `respect-rules`, AliDNS vs `--dns`).
