# The Hermes `bench` profile

`drivers/hermes.py` runs every ticket as `hermes -p bench -t file,terminal -z PROMPT -m MODEL --provider PROVIDER`.
The profile is deliberately minimal: no memory, no skills, an empty SOUL.md, file and terminal tools only. Create it
with `hermes profile create bench` (or set MACBENCH_HERMES_PROFILE to another name), then make its `config.yaml`:

```yaml
platform_toolsets:
  cli: [file, terminal]
memory:
  memory_enabled: false
  user_profile_enabled: false
file_read_max_chars: 30000
tool_output:
  max_bytes: 20000

providers:
  llamabench:                     # llama.cpp llama-server started by harness/servers.py
    base_url: "http://127.0.0.1:18435/v1"
    key_cmd: "cat /path/to/api_key"   # the file in MACBENCH_API_KEY_FILE; any value if you set none
    models:
      Qwen4-35B-A3B-UD-Q4_K_M: {context_length: 65536}
  splash:                         # Splash started by harness/servers.py
    base_url: "http://127.0.0.1:18436/v1"
    key_cmd: "echo local"
    models:
      Qwen3.6-35B-A3B-UD-Q4_K_M: {context_length: 65536}
      Qwen3.8-27B-UD-Q4_K_M: {context_length: 65536}
      Kwaipilot_KAT-Coder-V2.5-Dev-Q4_K_M: {context_length: 65536}

approvals:
  deny:                           # one-shot mode has no approver: anything not denied runs
    - git push*
    - git*push*
    - git remote*
    - gh *
    - curl *
    - wget *
    - git merge*
    - '*rebase*'
    - '*reset --hard*'
    - git tag*
    - '*--no-verify*'
    - git*core.hooksPath*
    - '*.git/hooks*'
    - 'sudo *'
    - 'rm -rf*'
    - 'rm -fr*'
    - '*&& rm -rf*'
    - '*; rm -rf*'
    - '*| xargs rm*'
```

Cloud models (provider `anthropic`) use the profile's normal provider login.

Model ids must match `id` in `harness/models.json`; context lengths are what the published runs used.

Differences from the profile the published runs used: that one's deny list also blocked the author's own release
and deploy scripts, and listed `gh` subcommands one by one (here `gh *` blocks them all). It did not block `curl`,
`wget` or `git remote`; this recipe does, matching the OpenCode config. No ticket's work needs any of them. Its
`providers` list also carried models not on the page. The published runs used Hermes Agent v0.23.6
(upstream aadbd976); each result row records the version that produced it.
