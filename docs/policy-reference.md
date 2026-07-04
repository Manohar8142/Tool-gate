# Policy reference

Policies are YAML. Rules are evaluated **top-down; the first rule whose tool
pattern matches and whose conditions all hold decides the call**. If no rule
fires, `default` applies.

## Top-level keys

```yaml
version: 1               # informational for now
default: allow           # allow | deny | require_approval — applies when no rule fires
taint_sources: []        # tool patterns whose OUTPUT is untrusted
rules: []                # ordered list of rules
```

### `default`

For high-security deployments set `default: deny` and explicitly allow-list
tools — the same posture as a firewall.

### `taint_sources`

Patterns (fnmatch, e.g. `"email.read*"`, `"browser.*"`) naming tools whose
output can contain attacker-controlled text: web fetches, inbound email,
tickets, documents. When one executes, the session is marked **tainted** for
its lifetime, and any rule with `session_tainted: true` becomes armed.

## Rule schema

```yaml
- name: unique-rule-name          # required — appears in decisions and audit log
  match: "db.*"                   # required — pattern or list of patterns (fnmatch)
  action: deny                    # required — allow | deny | require_approval
  reason: human-readable text     # optional — shown to the agent/user and logged
  when:                           # optional — ALL conditions must hold
    args_regex: "(?i)drop table"  # regex searched in JSON-serialized call args
    max_calls:                    # fires once N matching calls ran inside the window
      count: 5
      window_seconds: 60
    session_tainted: true         # session taint flag must equal this value
    after_tool: "web.fetch"       # a matching tool ran earlier in this session
```

Notes:

- A rule with no `when` block fires for every matching call — use for
  unconditional denies or always-ask tools (`deploy.*`).
- `action: allow` rules are useful above stricter rules as targeted
  exceptions (first match wins).
- `args_regex` runs against the *serialized JSON* of the arguments, so it
  sees keys and nested values alike. Anchor patterns carefully.
- `max_calls` counts **already-executed** calls in the window; the call that
  reaches the limit is the one that triggers the rule.

## Recipes

**Firewall posture (deny by default):**

```yaml
default: deny
rules:
  - { name: reads-ok, match: ["fs.read", "db.query"], action: allow }
  - { name: search-ok, match: "web.search", action: allow }
```

**Prompt-injection blast-radius control:**

```yaml
taint_sources: ["web.*", "email.read*"]
rules:
  - name: gate-the-sinks
    match: ["email.send", "http.post", "fs.write", "shell.*"]
    when: { session_tainted: true }
    action: require_approval
```

**Data-exfiltration tripwire (volume anomaly):**

```yaml
rules:
  - name: bulk-read-tripwire
    match: "db.query"
    when: { max_calls: { count: 10, window_seconds: 120 } }
    action: require_approval
```
