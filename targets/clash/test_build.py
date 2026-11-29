from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import subprocess
import sys

import build


class BuildTests(unittest.TestCase):
    def test_global_domains_override_cn_routing_and_dns_in_all_clients(self) -> None:
        root = Path(__file__).resolve().parents[2]
        domains = build.load_domains(str(root / "rules" / "global-domains.list"))
        for platform in build.PLATFORMS:
            for profile in ("backcn", "cnip"):
                with self.subTest(platform=platform, profile=profile):
                    text = build.render(
                        profile, ["kbyshiyori.com"], [], "https://dns.example/dns-query",
                        platform=platform, global_domains=domains,
                    )
                    rule = f"  - DOMAIN-SUFFIX,kbyshiyori.com,{build.GROUP_GLOBAL}\n"
                    dns_policy = (
                        '    "+.kbyshiyori.com": '
                        f'"https://dns.example/dns-query#{build.GROUP_GLOBAL}"'
                    )
                    self.assertIn(rule, text)
                    self.assertIn(dns_policy, text)
                    self.assertEqual(text.count('    "+.kbyshiyori.com":'), 1)
                    self.assertLess(text.index(rule), text.index("  - RULE-SET,cn-domain,"))
                    self.assertLess(text.index(rule), text.index("  - DOMAIN-SUFFIX,kbyshiyori.com,", text.index(rule) + len(rule)))
                    self.assertNotIn("  - DOMAIN,pikvm.kbyshiyori.com,DIRECT", text)
                    self.assertNotIn("    pikvm.kbyshiyori.com: system", text)

    def test_cli_defaults_and_sunset_profiles_produce_the_same_client_config(self) -> None:
        root = Path(__file__).resolve().parents[2]
        with TemporaryDirectory() as directory:
            output = Path(directory) / "profile.yaml"
            command = [
                sys.executable, str(root / "targets/clash/build.py"),
                "--rules", str(root / "rules/redirect-to-cn.list"),
                "--direct-rules", str(root / "rules/direct.list"),
                "--android-apps", str(root / "rules/android-apps.list"),
                "--policy-domains", str(root / "rules/policy-domains.list"),
                "--out", str(output),
            ]
            for platform in build.PLATFORMS:
                with self.subTest(platform=platform):
                    args = command + ["--platform", platform]
                    subprocess.run(args, check=True, capture_output=True, text=True)
                    baseline = output.read_text()
                    self.assertIn(f"DOMAIN-SUFFIX,kbyshiyori.com,{build.GROUP_GLOBAL}", baseline)
                    self.assertNotIn("pikvm.kbyshiyori.com: system", baseline)
                    if platform == "hako":
                        self.assertIn(f"DOMAIN-SUFFIX,muse.ai,{build.GROUP_AGENTS}", baseline)
                        self.assertIn(f"DOMAIN-SUFFIX,cursor.com,{build.GROUP_AGENTS}", baseline)
                        self.assertIn(f"DOMAIN-SUFFIX,cursor.sh,{build.GROUP_AGENTS}", baseline)
                    for profile in ("backcn", "cnip"):
                        result = subprocess.run(
                            args + ["--profile", profile], check=True, capture_output=True, text=True,
                        )
                        self.assertIn("SUNSET", result.stderr)
                        self.assertEqual(output.read_text(), baseline)
            rejected = subprocess.run(
                command + ["--platform", "muse"], capture_output=True, text=True,
            )
            self.assertNotEqual(rejected.returncode, 0)

    def test_location_profiles_are_sunset_for_all_clients(self) -> None:
        self.assertEqual(build.PLATFORMS, ("hako", "verge", "flclash"))
        for platform in build.PLATFORMS:
            with self.subTest(platform=platform):
                backcn = build.render("backcn", ["xiaohongshu.com"], [], "", platform)
                cnip = build.render("cnip", ["xiaohongshu.com"], [], "", platform)
                self.assertEqual(backcn, cnip)
                self.assertIn(f"MATCH,{build.GROUP_FINAL}", backcn)
                self.assertIn("enhanced-mode: redir-host", backcn)
                self.assertNotIn("  - name: PROXY", backcn)
        with self.assertRaises(ValueError):
            build.render("", [], [], "", "muse")

    def test_direct_intents_are_translated(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "direct.list"
            path.write_text(
                "ip-cidr,192.0.2.1/32\n"
                "domain-suffix,example.com\n"
                "protocol-port,udp,443\n",
                encoding="utf-8",
            )
            self.assertEqual(
                build.load_direct_rules(str(path)),
                [
                    "IP-CIDR,192.0.2.1/32,DIRECT,no-resolve",
                    "DOMAIN-SUFFIX,example.com,DIRECT",
                    "AND,((NETWORK,udp),(DST-PORT,443)),DIRECT",
                ],
            )

    def test_private_provider_is_a_local_file_without_embedded_nodes(self) -> None:
        text = build.render("cnip", [], [], "")
        self.assertIn("  private-provider:\n    type: file", text)
        self.assertIn(f'    path: "{build.PRIVATE_PROVIDER_PATH}"', text)
        self.assertIn(f'      url: "{build.HEALTH_CHECK_URL}"', text)
        self.assertIn("      expected-status: 200", text)
        self.assertNotIn("gstatic.com", text)
        self.assertNotIn("    url: \"https://example.invalid/", text)
        self.assertIn("      - REJECT", text)
        self.assertNotIn("proxies:\n  - name:", text)
        self.assertNotIn("password:", text)

    def test_hako_youtube_inherits_global_but_accepts_individual_nodes(self) -> None:
        text = build.render("", [], [], "https://dns.example/dns-query")
        self.assertIn(f"  - RULE-SET,youtube,{build.GROUP_YOUTUBE}", text)
        self.assertIn(
            f'    "rule-set:youtube": "https://dns.example/dns-query#{build.GROUP_YOUTUBE}"', text,
        )
        group = text.split(f'  - name: "{build.GROUP_YOUTUBE}"\n', 1)[1].split("  - name:", 1)[0]
        self.assertIn(f'      - "{build.GROUP_GLOBAL}"', group)
        self.assertIn("    use:\n      - private-provider", group)

    def test_game_domain_rules_keep_only_the_game_group(self) -> None:
        rules = [
            f"DOMAIN-SUFFIX,hoyoverse.com,{build.GROUP_GAME}",
            f"DOMAIN-SUFFIX,chase.com,{build.GROUP_NA}",
            f"DOMAIN-SUFFIX,tailscale.com,{build.GROUP_GLOBAL}",
            f"DOMAIN-SUFFIX,18comic.vip,{build.GROUP_18}",
        ]
        self.assertEqual(
            build.game_domain_rules(rules),
            [f"DOMAIN-SUFFIX,hoyoverse.com,{build.GROUP_GAME}"],
        )

    def test_hako_ignores_android_apps_and_flclash_policy_domains(self) -> None:
        root = Path(__file__).resolve().parents[2]
        apps = build.load_android_apps(str(root / "rules" / "android-apps.list"))
        policy_domains = build.load_policy_domains(
            str(root / "rules" / "policy-domains.list")
        )
        baseline = build.render(
            "backcn", ["xiaohongshu.com"], [], "https://dns.example/dns-query"
        )
        with_lists = build.render(
            "backcn",
            ["xiaohongshu.com"],
            [],
            "https://dns.example/dns-query",
            "hako",
            apps,
            policy_domains,
        )
        self.assertEqual(baseline, with_lists)
        self.assertNotIn("PROCESS-NAME,com.Slack", with_lists)
        self.assertNotIn("PROCESS-NAME,com.tailscale.ipn", with_lists)
        self.assertNotIn("PROCESS-NAME,us.zoom.videomeetings", with_lists)
        self.assertNotIn(f"DOMAIN-SUFFIX,okta.com,{build.GROUP_NA}", with_lists)
        self.assertNotIn(f"DOMAIN-SUFFIX,slack.com,{build.GROUP_NA}", with_lists)
        self.assertNotIn(f"DOMAIN-SUFFIX,tailscale.com,{build.GROUP_GLOBAL}", with_lists)
        self.assertNotIn(f"  - name: \"{build.GROUP_NA}\"", with_lists)
        self.assertNotIn('"+.ts.net"', with_lists)

    def test_verge_is_a_six_group_universal_profile(self) -> None:
        root = Path(__file__).resolve().parents[2]
        muse_rules = build.load_muse_rules(str(root / "rules" / "muse.list"))
        policy_domains = build.load_policy_domains(
            str(root / "rules" / "policy-domains.list")
        )
        text = build.render(
            "backcn", ["xiaohongshu.com"],
            ["IP-CIDR,192.0.2.1/32,DIRECT,no-resolve"],
            "https://dns.example/dns-query", "verge", None, policy_domains, muse_rules,
        )
        same_if_cnip = build.render(
            "cnip", ["xiaohongshu.com"],
            ["IP-CIDR,192.0.2.1/32,DIRECT,no-resolve"],
            "https://dns.example/dns-query", "verge", None, policy_domains, muse_rules,
        )
        self.assertEqual(text, same_if_cnip)
        self.assertIn("find-process-mode: always", text)
        self.assertIn("enhanced-mode: redir-host", text)
        self.assertIn("respect-rules: true", text)
        self.assertNotIn("store-fake-ip:", text)
        self.assertNotIn("  - name: PROXY\n", text)
        self.assertNotIn("  - name: YouTube\n", text)
        self.assertNotIn('  - name: "原神"', text)
        self.assertNotIn(f"  - name: \"{build.GROUP_18}\"", text)
        self.assertNotIn(f"  - name: \"{build.GROUP_NA}\"", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,chase.com,{build.GROUP_NA}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,okta.com,{build.GROUP_NA}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,slack.com,{build.GROUP_NA}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,zoom.us,{build.GROUP_NA}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,tailscale.com,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,claude.ai,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,grok.com,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,icloud.com,{build.GROUP_GLOBAL}", text)
        self.assertNotIn("PROCESS-NAME,com.Slack", text)
        self.assertNotIn("PROCESS-NAME,com.tailscale.ipn", text)
        self.assertNotIn("PROCESS-NAME,com.anthropic.claude", text)
        self.assertNotIn("PROCESS-NAME,ai.x.grok", text)
        self.assertNotIn("PROCESS-NAME,com.x8bit.bitwarden", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,bitwarden.com,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,vault.kbyshiyori.com,{build.GROUP_GLOBAL}", text)
        self.assertNotIn("PROCESS-NAME,us.zoom.videomeetings", text)
        self.assertNotIn('"+.ts.net"', text)
        self.assertNotIn(f"DOMAIN-SUFFIX,18comic.vip,{build.GROUP_18}", text)
        group_block = text.split("proxy-groups:\n", 1)[1].split("rule-providers:", 1)[0]
        self.assertEqual(group_block.count("  - name:"), len(build.VERGE_SELECT_GROUPS) + 1)

        def group_pos(name: str) -> int:
            return group_block.index(f"  - name: \"{name}\"")

        self.assertLess(group_pos(build.GROUP_YOUTUBE), group_pos(build.GROUP_MUSE))
        self.assertLess(group_pos(build.GROUP_MUSE), group_pos(build.GROUP_GAME))
        self.assertLess(group_pos(build.GROUP_GAME), group_pos(build.GROUP_GLOBAL))
        self.assertLess(group_pos(build.GROUP_GLOBAL), group_pos(build.GROUP_CN))
        self.assertLess(group_pos(build.GROUP_CN), group_pos(build.GROUP_FINAL))
        youtube_group = text.split(f'  - name: "{build.GROUP_YOUTUBE}"\n', 1)[1].split(
            "  - name:", 1
        )[0]
        game_group = text.split(f'  - name: "{build.GROUP_GAME}"\n', 1)[1].split(
            "  - name:", 1
        )[0]
        self.assertIn(f'      - "{build.GROUP_GLOBAL}"', youtube_group)
        self.assertIn("    use:\n      - private-provider", game_group)
        self.assertIn("      - DIRECT", game_group)
        self.assertIn(f'      - "{build.GROUP_FINAL}"', game_group)
        self.assertIn(f"DOMAIN-SUFFIX,muse.ai,{build.GROUP_MUSE}", text)
        self.assertIn(f"DOMAIN-SUFFIX,hoyoverse.com,{build.GROUP_GAME}", text)
        self.assertIn(f"DOMAIN-SUFFIX,mihoyo.com,{build.GROUP_GAME}", text)
        self.assertIn(f"PROCESS-NAME,YuanShen.exe,{build.GROUP_GAME}", text)
        self.assertIn(f"RULE-SET,youtube,{build.GROUP_YOUTUBE}", text)
        self.assertIn(f"RULE-SET,acl-gfw,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,xiaohongshu.com,{build.GROUP_CN}", text)
        self.assertIn(f"GEOIP,CN,{build.GROUP_CN},no-resolve", text)
        self.assertIn(f"MATCH,{build.GROUP_FINAL}", text)
        self.assertLess(
            text.index(f"DOMAIN-SUFFIX,muse.ai,{build.GROUP_MUSE}"),
            text.index(f"DOMAIN-SUFFIX,hoyoverse.com,{build.GROUP_GAME}"),
        )
        self.assertLess(
            text.index(f"DOMAIN-SUFFIX,hoyoverse.com,{build.GROUP_GAME}"),
            text.index(f"PROCESS-NAME,YuanShen.exe,{build.GROUP_GAME}"),
        )
        self.assertLess(
            text.index(f"PROCESS-NAME,YuanShen.exe,{build.GROUP_GAME}"),
            text.index("IP-CIDR,192.0.2.1/32,DIRECT,no-resolve"),
        )
        self.assertLess(
            text.index(f"PROCESS-NAME,YuanShen.exe,{build.GROUP_GAME}"),
            text.index(f"RULE-SET,youtube,{build.GROUP_YOUTUBE}"),
        )
        self.assertIn('    "+.muse.ai": "https://dns.example/dns-query#🎨 Muse"', text)
        self.assertIn(
            '    "+.hoyoverse.com": "https://dns.example/dns-query#🎮 游戏"',
            text,
        )
        self.assertIn(
            '    "rule-set:youtube": "https://dns.example/dns-query#📺 YouTube"',
            text,
        )
        self.assertIn(
            '    "+.xiaohongshu.com": "https://223.5.5.5/dns-query#🇨🇳 中国代理"',
            text,
        )
        self.assertNotIn('"https://dns.example/dns-query"', text)
        self.assertNotIn("PROCESS-NAME,YuanShen.exe", build.render("backcn", [], [], ""))
        self.assertNotIn("geolocation-!cn", text)
        self.assertIn(
            f"{build.ACL4SSR_BASE}/Providers/ProxyGFWlist.yaml",
            text,
        )

    def test_android_apps_keep_first_group_and_exact_package_case(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "apps.list"
            path.write_text(
                "🇨🇦 北美,com.google.android.youtube,YouTube\n"
                "🎯 全球直连,com.google.android.youtube,YouTube again\n"
                "🎯 全球直连,com.Slack,Slack\n"
                "🎯 全球直连,com.follow.clash,FIClash\n",
                encoding="utf-8",
            )
            self.assertEqual(
                build.load_android_apps(str(path)),
                {
                    "🇨🇦 北美": ["com.google.android.youtube"],
                    "🎮 游戏": [],
                    "🎯 全球直连": ["com.Slack"],
                },
            )

    def test_flclash_resolver_binds_cn_side_groups_to_alidns(self) -> None:
        foreign = "https://dns.example/dns-query"
        self.assertEqual(
            build._flclash_resolver(build.GROUP_GAME, foreign),
            f'"{build.CN_DNS}#{build.GROUP_GAME}"',
        )
        self.assertEqual(
            build._flclash_resolver(build.GROUP_FINAL, foreign),
            f'"{build.CN_DNS}#{build.GROUP_FINAL}"',
        )
        self.assertEqual(
            build._flclash_resolver(build.GROUP_NA, foreign),
            f'"{foreign}#{build.GROUP_NA}"',
        )
        self.assertEqual(build._flclash_resolver("DIRECT", foreign), "system")
        self.assertEqual(build._flclash_resolver("REJECT", foreign), "system")

    def test_flclash_is_a_single_profile_with_location_switch_groups(self) -> None:
        root = Path(__file__).resolve().parents[2]
        apps = build.load_android_apps(str(root / "rules" / "android-apps.list"))
        policy_domains = build.load_policy_domains(
            str(root / "rules" / "policy-domains.list")
        )
        text = build.render(
            "backcn", ["xiaohongshu.com"], [],
            "https://dns.example/dns-query", "flclash", apps, policy_domains,
        )
        same_if_cnip = build.render(
            "cnip", ["xiaohongshu.com"], [],
            "https://dns.example/dns-query", "flclash", apps, policy_domains,
        )
        self.assertEqual(text, same_if_cnip)
        self.assertIn("find-process-mode: always", text)
        self.assertIn("enhanced-mode: redir-host", text)
        self.assertIn("respect-rules: true", text)
        self.assertIn("nameserver-policy:", text)
        self.assertIn('    "+.lan": system', text)
        self.assertIn('    "+.local": system', text)
        self.assertIn('    "+.ts.net": system', text)
        self.assertNotIn("DOMAIN-SUFFIX,ts.net,", text)
        self.assertIn(
            f'    - "https://223.5.5.5/dns-query#{build.GROUP_FINAL}"',
            text,
        )
        self.assertIn(
            f'    "+.xiaohongshu.com": "https://223.5.5.5/dns-query#{build.GROUP_FINAL}"',
            text,
        )
        self.assertIn(
            f'    "+.18comic.vip": "https://dns.example/dns-query#{build.GROUP_18}"',
            text,
        )
        self.assertIn(
            f'    "+.missav.ai": "https://dns.example/dns-query#{build.GROUP_MISSAV}"',
            text,
        )
        self.assertIn(
            '    "+.browsercrp.vivo.com.cn": '
            f'"https://223.5.5.5/dns-query#{build.GROUP_SAFE}"',
            text,
        )
        self.assertIn(
            f'    "+.chase.com": "https://dns.example/dns-query#{build.GROUP_NA}"',
            text,
        )
        self.assertIn(
            f'    "+.okta.com": "https://dns.example/dns-query#{build.GROUP_NA}"',
            text,
        )
        self.assertIn(
            f'    "+.login.microsoft.com": "https://dns.example/dns-query#{build.GROUP_NA}"',
            text,
        )
        self.assertIn(
            f'    "+.tailscale.com": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            f'    "+.claude.ai": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            f'    "+.grok.com": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            f'    "+.bitwarden.com": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            f'    "+.bitwarden.net": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            f'    "+.bitwarden.eu": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            f'    "+.vault.kbyshiyori.com": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            f'    "+.icloud.com": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertNotIn(
            f'    "+.icloud.com.cn": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertNotIn('"+.hoyoverse.com":', text)
        self.assertNotIn('"+.mihoyo.com":', text)
        self.assertIn(
            f'    "rule-set:youtube": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            f'    "rule-set:acl-gfw": "https://dns.example/dns-query#{build.GROUP_GLOBAL}"',
            text,
        )
        self.assertIn(
            '    "rule-set:acl-cn-domain": '
            f'"https://223.5.5.5/dns-query#{build.GROUP_FINAL}"',
            text,
        )
        self.assertNotIn('"https://dns.example/dns-query"', text)
        self.assertNotIn('"https://223.5.5.5/dns-query"', text)
        self.assertIn("proxy-server-nameserver:\n    - system", text)
        self.assertNotIn("direct-nameserver:", text)
        self.assertNotIn("enhanced-mode: fake-ip", text)
        default_dns = build.render(
            "backcn", ["xiaohongshu.com"], [], "", "flclash", apps, policy_domains,
        )
        self.assertIn(
            f'    "rule-set:youtube": "https://1.1.1.1/dns-query#{build.GROUP_GLOBAL}"',
            default_dns,
        )
        self.assertNotIn('"+.hoyoverse.com":', default_dns)
        self.assertNotIn("dns.example", default_dns)
        self.assertIn(f"PROCESS-NAME,com.chase.sig.android,{build.GROUP_NA}", text)
        self.assertIn(f"PROCESS-NAME,com.miHoYo.Yuanshen,{build.GROUP_GAME}", text)
        self.assertIn(f"PROCESS-NAME,com.google.android.youtube,{build.GROUP_NA}", text)
        self.assertNotIn(f"PROCESS-NAME,com.google.android.youtube,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,com.facebook.aura,{build.GROUP_NA}", text)
        self.assertNotIn(f"PROCESS-NAME,com.facebook.aura,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,com.azure.authenticator,{build.GROUP_NA}", text)
        self.assertNotIn(f"PROCESS-NAME,com.azure.authenticator,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,com.okta.android.auth,{build.GROUP_NA}", text)
        self.assertNotIn(f"PROCESS-NAME,com.okta.android.auth,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,com.microsoft.office.outlook,{build.GROUP_NA}", text)
        self.assertNotIn(f"PROCESS-NAME,com.microsoft.office.outlook,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,com.Slack,{build.GROUP_NA}", text)
        self.assertNotIn(f"PROCESS-NAME,com.Slack,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,com.tailscale.ipn,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"PROCESS-NAME,com.tailscale.ipn,{build.GROUP_NA}", text)
        self.assertIn(f"PROCESS-NAME,com.anthropic.claude,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,ai.x.grok,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,com.x8bit.bitwarden,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"PROCESS-NAME,com.x8bit.bitwarden,{build.GROUP_NA}", text)
        self.assertIn(f"PROCESS-NAME,us.zoom.videomeetings,{build.GROUP_NA}", text)
        self.assertNotIn(f"PROCESS-NAME,us.zoom.videomeetings,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,com.reddit.frontpage,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"PROCESS-NAME,jp.co.softbank.OfficialApp,{build.GROUP_GLOBAL}", text)
        self.assertIn("PROCESS-NAME,com.follow.clash,DIRECT", text)
        self.assertNotIn(f"PROCESS-NAME,com.follow.clash,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,18comic.vip,{build.GROUP_18}", text)
        self.assertIn(f"DOMAIN-SUFFIX,missav.ai,{build.GROUP_MISSAV}", text)
        self.assertIn(f"DOMAIN-SUFFIX,browsercrp.vivo.com.cn,{build.GROUP_SAFE}", text)
        self.assertIn(f"DOMAIN-SUFFIX,chase.com,{build.GROUP_NA}", text)
        self.assertIn(f"DOMAIN-SUFFIX,okta.com,{build.GROUP_NA}", text)
        self.assertIn(f"DOMAIN-SUFFIX,login.microsoft.com,{build.GROUP_NA}", text)
        self.assertIn(f"DOMAIN-SUFFIX,microsoftonline.com,{build.GROUP_NA}", text)
        self.assertIn(f"DOMAIN-SUFFIX,slack.com,{build.GROUP_NA}", text)
        self.assertIn(f"DOMAIN-SUFFIX,zoom.us,{build.GROUP_NA}", text)
        self.assertIn(f"DOMAIN-SUFFIX,tailscale.com,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,tailscale.com,{build.GROUP_NA}", text)
        self.assertIn(f"DOMAIN-SUFFIX,claude.ai,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,anthropic.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,claudeusercontent.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,grok.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,x.ai,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,bitwarden.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,bitwarden.net,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,bitwarden.eu,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,vault.kbyshiyori.com,{build.GROUP_GLOBAL}", text)
        self.assertIn("DOMAIN,pikvm.kbyshiyori.com,DIRECT", text)
        self.assertIn(f"DOMAIN-SUFFIX,icloud.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,icloud-content.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,apple-cloudkit.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,me.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,mac.com,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,apple-dns.net,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,icloud.com.cn,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,icloud.cn,{build.GROUP_GLOBAL}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,ts.net,{build.GROUP_NA}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,ts.net,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,outlook.com,{build.GROUP_NA}", text)
        for rule in build.game_domain_rules(policy_domains):
            domain = rule.split(",")[1]
            self.assertNotIn(f"DOMAIN-SUFFIX,{domain},", text)
            self.assertNotIn(f'"+.{domain}":', text)
        game_rules = [
            line.strip() for line in text.split("rules:\n", 1)[1].splitlines()
            if line.endswith(f",{build.GROUP_GAME}")
        ]
        self.assertEqual(
            game_rules, [f"- PROCESS-NAME,com.miHoYo.Yuanshen,{build.GROUP_GAME}"]
        )
        self.assertNotIn(f"DOMAIN-SUFFIX,18comic.vip,{build.GROUP_NA}", text)
        self.assertNotIn(f"DOMAIN-SUFFIX,missav.ai,{build.GROUP_GAME}", text)
        self.assertIn(f"  - name: \"{build.GROUP_FINAL}\"\n    type: select", text)
        self.assertIn(f"  - name: \"{build.GROUP_GLOBAL}\"\n    type: select", text)
        self.assertIn(f"  - name: \"{build.GROUP_18}\"\n    type: select", text)
        self.assertIn(f"  - name: \"{build.GROUP_MISSAV}\"\n    type: select", text)
        self.assertIn(f"  - name: \"{build.GROUP_SAFE}\"\n    type: select", text)
        self.assertNotIn("  - name: YouTube\n", text)
        self.assertIn(f"RULE-SET,youtube,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"RULE-SET,acl-gfw,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"RULE-SET,acl-proxy-media,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"RULE-SET,acl-telegram,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"RULE-SET,acl-cn-domain,{build.GROUP_FINAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,xiaohongshu.com,{build.GROUP_FINAL}", text)
        self.assertIn(f"GEOIP,CN,{build.GROUP_FINAL},no-resolve", text)
        self.assertLess(
            text.index(f"DOMAIN-SUFFIX,18comic.vip,{build.GROUP_18}"),
            text.index(f"DOMAIN-SUFFIX,missav.ai,{build.GROUP_MISSAV}"),
        )
        self.assertLess(
            text.index(f"DOMAIN-SUFFIX,missav.ai,{build.GROUP_MISSAV}"),
            text.index(f"DOMAIN-SUFFIX,browsercrp.vivo.com.cn,{build.GROUP_SAFE}"),
        )
        self.assertLess(
            text.index(f"DOMAIN-SUFFIX,browsercrp.vivo.com.cn,{build.GROUP_SAFE}"),
            text.index(f"DOMAIN-SUFFIX,chase.com,{build.GROUP_NA}"),
        )
        self.assertLess(
            text.index(f"DOMAIN-SUFFIX,chase.com,{build.GROUP_NA}"),
            text.index(f"PROCESS-NAME,com.miHoYo.Yuanshen,{build.GROUP_GAME}"),
        )
        self.assertLess(
            text.index(f"PROCESS-NAME,com.miHoYo.Yuanshen,{build.GROUP_GAME}"),
            text.index(f"PROCESS-NAME,com.chase.sig.android,{build.GROUP_NA}"),
        )
        self.assertLess(
            text.index(f"PROCESS-NAME,com.chase.sig.android,{build.GROUP_NA}"),
            text.index(f"PROCESS-NAME,com.reddit.frontpage,{build.GROUP_GLOBAL}"),
        )
        self.assertLess(
            text.index(f"PROCESS-NAME,com.reddit.frontpage,{build.GROUP_GLOBAL}"),
            text.index(f"MATCH,{build.GROUP_FINAL}"),
        )
        group_block = text.split("proxy-groups:\n", 1)[1].split("rule-providers:", 1)[0]
        def group_pos(name: str) -> int:
            return group_block.index(f"  - name: \"{name}\"")

        self.assertLess(group_pos(build.GROUP_18), group_pos(build.GROUP_MISSAV))
        self.assertLess(group_pos(build.GROUP_MISSAV), group_pos(build.GROUP_SAFE))
        self.assertLess(group_pos(build.GROUP_SAFE), group_pos(build.GROUP_GAME))
        self.assertLess(group_pos(build.GROUP_GAME), group_pos(build.GROUP_NA))
        self.assertLess(group_pos(build.GROUP_NA), group_pos(build.GROUP_GLOBAL))
        self.assertLess(group_pos(build.GROUP_GLOBAL), group_pos(build.GROUP_FINAL))
        self.assertNotIn("geolocation-!cn", text)
        self.assertNotIn("GEOIP,!CN", text)
        self.assertIn("ACL4SSR", build.render("", [], [], ""))
        self.assertIn(
            f"{build.ACL4SSR_BASE}/Providers/ProxyGFWlist.yaml",
            text,
        )

    def test_muse_rules_accept_domain_and_suffix(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "muse.list"
            path.write_text(
                "domain-suffix,muse.ai\n"
                "domain,auth.meta.com\n"
                "# comment\n"
                "domain,www.multimango.com\n",
                encoding="utf-8",
            )
            self.assertEqual(
                build.load_muse_rules(str(path)),
                [
                    f"DOMAIN-SUFFIX,muse.ai,{build.GROUP_MUSE}",
                    f"DOMAIN,auth.meta.com,{build.GROUP_MUSE}",
                    f"DOMAIN,www.multimango.com,{build.GROUP_MUSE}",
                ],
            )

    def test_hako_is_a_five_group_universal_profile(self) -> None:
        root = Path(__file__).resolve().parents[2]
        muse_rules = build.load_muse_rules(str(root / "rules" / "muse.list"))
        text = build.render(
            "backcn", ["xiaohongshu.com"], [],
            "https://dns.example/dns-query", "hako", None, None, muse_rules,
        )
        same_if_cnip = build.render(
            "cnip", ["xiaohongshu.com"], [],
            "https://dns.example/dns-query", "hako", None, None, muse_rules,
        )
        self.assertEqual(text, same_if_cnip)
        self.assertIn("enhanced-mode: redir-host", text)
        self.assertIn("respect-rules: true", text)
        self.assertNotIn("find-process-mode:", text)
        self.assertNotIn("PROCESS-NAME,", text)
        self.assertNotIn("store-fake-ip:", text)
        self.assertNotIn("  - name: PROXY\n", text)
        self.assertNotIn("  - name: YouTube\n", text)
        self.assertNotIn(f"  - name: \"{build.GROUP_18}\"", text)
        self.assertNotIn(f"  - name: \"{build.GROUP_NA}\"", text)
        self.assertNotIn(f"  - name: \"{build.GROUP_GAME}\"", text)
        group_block = text.split("proxy-groups:\n", 1)[1].split("rule-providers:", 1)[0]
        self.assertEqual(group_block.count("  - name:"), len(build.HAKO_SELECT_GROUPS) + 1)

        def group_pos(name: str) -> int:
            return group_block.index(f"  - name: \"{name}\"")

        self.assertLess(group_pos(build.GROUP_YOUTUBE), group_pos(build.GROUP_AGENTS))
        self.assertLess(group_pos(build.GROUP_AGENTS), group_pos(build.GROUP_GLOBAL))
        self.assertLess(group_pos(build.GROUP_GLOBAL), group_pos(build.GROUP_CN))
        self.assertLess(group_pos(build.GROUP_CN), group_pos(build.GROUP_FINAL))
        youtube_group = text.split(f'  - name: "{build.GROUP_YOUTUBE}"\n', 1)[1].split(
            "  - name:", 1
        )[0]
        muse_group = text.split(f'  - name: "{build.GROUP_AGENTS}"\n', 1)[1].split(
            "  - name:", 1
        )[0]
        self.assertIn(f'      - "{build.GROUP_GLOBAL}"', youtube_group)
        self.assertIn(f'      - "{build.GROUP_GLOBAL}"', muse_group)
        self.assertIn("    use:\n      - private-provider", muse_group)
        self.assertIn(f"DOMAIN-SUFFIX,muse.ai,{build.GROUP_AGENTS}", text)
        self.assertIn(f"DOMAIN,auth.meta.com,{build.GROUP_AGENTS}", text)
        self.assertIn(f"DOMAIN,api.meta.ai,{build.GROUP_AGENTS}", text)
        self.assertIn(f"DOMAIN,hatch-api.meta.ai,{build.GROUP_AGENTS}", text)
        self.assertIn(f"DOMAIN,hatch.metaaivm.com,{build.GROUP_AGENTS}", text)
        self.assertIn(f"DOMAIN,www.multimango.com,{build.GROUP_AGENTS}", text)
        self.assertIn(f"DOMAIN-SUFFIX,cursor.com,{build.GROUP_AGENTS}", text)
        self.assertIn(f"DOMAIN-SUFFIX,cursor.sh,{build.GROUP_AGENTS}", text)
        self.assertNotIn(f"  - name: \"{build.GROUP_MUSE}\"", text)
        self.assertNotIn("graph.facebook.com", text)
        self.assertNotIn("facebook.com", text)
        self.assertIn(f"RULE-SET,youtube,{build.GROUP_YOUTUBE}", text)
        self.assertIn(f"RULE-SET,acl-gfw,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"RULE-SET,acl-proxy-media,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"RULE-SET,acl-telegram,{build.GROUP_GLOBAL}", text)
        self.assertIn(f"DOMAIN-SUFFIX,xiaohongshu.com,{build.GROUP_CN}", text)
        self.assertIn(f"RULE-SET,acl-cn-domain,{build.GROUP_CN}", text)
        self.assertIn(f"RULE-SET,cn-domain,{build.GROUP_CN}", text)
        self.assertIn(f"GEOIP,CN,{build.GROUP_CN},no-resolve", text)
        self.assertIn(f"MATCH,{build.GROUP_FINAL}", text)
        self.assertEqual(build.GROUP_CN, "🇨🇳 中国代理")
        self.assertEqual(build.HEALTH_CHECK_URL, "https://captive.apple.com")
        self.assertIn(f'      url: "{build.HEALTH_CHECK_URL}"', text)
        self.assertLess(
            text.index(f"GEOIP,CN,{build.GROUP_CN},no-resolve"),
            text.index(f"MATCH,{build.GROUP_FINAL}"),
        )
        self.assertLess(
            text.index(f"DOMAIN-SUFFIX,muse.ai,{build.GROUP_AGENTS}"),
            text.index(f"RULE-SET,youtube,{build.GROUP_YOUTUBE}"),
        )
        self.assertLess(
            text.index(f"RULE-SET,youtube,{build.GROUP_YOUTUBE}"),
            text.index(f"RULE-SET,acl-gfw,{build.GROUP_GLOBAL}"),
        )
        self.assertLess(
            text.index(f"RULE-SET,acl-gfw,{build.GROUP_GLOBAL}"),
            text.index(f"GEOIP,CN,{build.GROUP_CN},no-resolve"),
        )
        self.assertIn('    "+.muse.ai": "https://dns.example/dns-query#🤖 Agents"', text)
        self.assertIn('    "auth.meta.com": "https://dns.example/dns-query#🤖 Agents"', text)
        self.assertNotIn("graph.facebook.com", text)
        self.assertIn(
            '    "+.xiaohongshu.com": "https://223.5.5.5/dns-query#🇨🇳 中国代理"',
            text,
        )
        self.assertIn(
            '    "rule-set:youtube": "https://dns.example/dns-query#📺 YouTube"',
            text,
        )
        self.assertIn(
            '    "rule-set:acl-gfw": "https://dns.example/dns-query#🎯 全球直连"',
            text,
        )
        self.assertIn(
            '    "rule-set:acl-cn-domain": "https://223.5.5.5/dns-query#🇨🇳 中国代理"',
            text,
        )
        self.assertIn(
            f'    - "https://223.5.5.5/dns-query#{build.GROUP_FINAL}"',
            text,
        )
        self.assertNotIn('"https://dns.example/dns-query"', text)
        self.assertNotIn('"https://223.5.5.5/dns-query"', text)
        self.assertNotIn("geolocation-!cn", text)
        self.assertNotIn("GEOIP,!CN", text)
        self.assertNotIn("dns.nextdns.io", text)
        self.assertIn(
            f"{build.ACL4SSR_BASE}/Providers/ProxyGFWlist.yaml",
            text,
        )
        self.assertIn("ACL4SSR", build.render("", [], [], ""))


if __name__ == "__main__":
    unittest.main()
