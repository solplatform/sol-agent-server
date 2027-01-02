# Publishing (Two-Repo Model)

The project uses **two repositories**: private (source of truth) and public (cleaned copy).

## Repositories

| Remote | URL | Access | Purpose |
|--------|-----|--------|---------|
| **origin** | `github.com:xrpchange/sol-agent-server.git` | Private | Development, CI/CD, private data |
| **solplatform** | `github.com:solplatform/sol-agent-server.git` | Public | Public documentation and code |

## Why two repositories?

**Cannot** use one repository with two remotes:
- Private data (passwords, keys, internal addresses) will end up in the public repository
- Replacing with placeholders post-factum does not remove data from history
- Even with `git filter-repo`, old commits will remain in the public repository

**Solution:** two **independent** repositories with independent histories. The public one is a "cleaned copy".

## Publishing Flow

```
Private repository (xrpchange/sol-agent-server)
    │
    │  git clone git@github.com:xrpchange/sol-agent-server.git
    │
    ▼
Temporary copy (/tmp/sol-agent-server-publish)
    │
    │  git filter-repo --replace-text /tmp/filter-server.txt \
    │    --replace-message /tmp/filter-server.txt \
    │    --mailmap /tmp/mailmap-server.txt \
    │    --invert-paths --path docs/PUBLISH.md
    │  (removes: IPs, hostnames, paths, URLs, author emails, commit messages, docs/PUBLISH.md)
    │
    ▼
Public repository (solplatform/sol-agent-server)
    │
    │  git push solplatform main --force
```

## Replacing Private Data

`git-filter-repo --replace-text` treats strings as **literals** by default (regex only with
`regex:` prefix), so dots are **not escaped**. Order matters: longer strings before shorter ones
(`PLACEHOLDER_PROD_SERVER` → `PLACEHOLDER_SCRIPT_DOWNLOAD_URL` → `PLACEHOLDER_PROD_SERVER` → `PLACEHOLDER_PROD_SERVER`):

```
PLACEHOLDER_PROD_SERVER==>PLACEHOLDER_PROD_SERVER
PLACEHOLDER_SCRIPT_DOWNLOAD_URL==>PLACEHOLDER_SCRIPT_DOWNLOAD_URL
PLACEHOLDER_PROD_SERVER==>PLACEHOLDER_PROD_SERVER
PRIVATE_HOST_DOC.md==>PRIVATE_HOST_DOC.md
PLACEHOLDER_PROD_SERVER==>PLACEHOLDER_PROD_SERVER
PLACEHOLDER_PROD_SERVER==>PLACEHOLDER_PROD_SERVER
PLACEHOLDER_ADMIN_HOST==>PLACEHOLDER_ADMIN_HOST
PLACEHOLDER_DEPLOY_PATH/==>PLACEHOLDER_DEPLOY_PATH/
PLACEHOLDER_DEPLOY_PATH/==>PLACEHOLDER_DEPLOY_PATH/
PLACEHOLDER_DEV_PATH/==>PLACEHOLDER_DEV_PATH/
PLACEHOLDER_DEV_LAN_IP==>PLACEHOLDER_DEV_LAN_IP
PLACEHOLDER_DEV_LAN_IP==>PLACEHOLDER_DEV_LAN_IP
```

The same file is passed to `--replace-message` — otherwise `PLACEHOLDER_PROD_SERVER` remains in **commit
messages**.

Authors/committers (`--mailmap`, file `mailmap.txt`) — email `serj@PLACEHOLDER_PROD_SERVER` also contains
a private domain:

```
Serj <serj@solplatform.pro> <serj@PLACEHOLDER_PROD_SERVER>
```

**Private data that gets replaced:**
- Local IPs (`PLACEHOLDER_DEV_LAN_IP`, `PLACEHOLDER_DEV_LAN_IP`)
- Production server hostname (`PLACEHOLDER_PROD_SERVER`, `PLACEHOLDER_SCRIPT_DOWNLOAD_URL`, bare `PLACEHOLDER_PROD_SERVER`, `PLACEHOLDER_PROD_SERVER`)
- Absolute paths on server (`PLACEHOLDER_DEPLOY_PATH/...`, `PLACEHOLDER_DEPLOY_PATH/...`, `PLACEHOLDER_DEV_PATH/...`)
- Admin panel localhost ports (`PLACEHOLDER_ADMIN_HOST`)
- Commit author emails (`serj@PLACEHOLDER_PROD_SERVER` → `Serj <serj@solplatform.pro>`)

**Remains** (public information):
- Flexisip installation documentation
- Application code (`app/`)
- Indexing scripts
- Config examples (`.env.example`)

`docs/PUBLISH.md` is stored **in the private repository** (like in `sol-agent`), but does not end up in the public one:
during filtering it is excluded via `--invert-paths --path docs/PUBLISH.md` (see §"Manual publishing").

## Manual Publishing (verified 2026-12-25)

```bash
# 1. Clone private repository
cd /tmp && rm -rf sol-agent-server-publish
git clone git@github.com:xrpchange/sol-agent-server.git sol-agent-server-publish
cd sol-agent-server-publish

# 2. Substitutions + mailmap (literals, no dot escaping)
cat > /tmp/filter-server.txt <<'EOF'
PLACEHOLDER_PROD_SERVER==>PLACEHOLDER_PROD_SERVER
PLACEHOLDER_SCRIPT_DOWNLOAD_URL==>PLACEHOLDER_SCRIPT_DOWNLOAD_URL
PLACEHOLDER_PROD_SERVER==>PLACEHOLDER_PROD_SERVER
PRIVATE_HOST_DOC.md==>PRIVATE_HOST_DOC.md
PLACEHOLDER_PROD_SERVER==>PLACEHOLDER_PROD_SERVER
PLACEHOLDER_PROD_SERVER==>PLACEHOLDER_PROD_SERVER
PLACEHOLDER_ADMIN_HOST==>PLACEHOLDER_ADMIN_HOST
PLACEHOLDER_DEPLOY_PATH/==>PLACEHOLDER_DEPLOY_PATH/
PLACEHOLDER_DEPLOY_PATH/==>PLACEHOLDER_DEPLOY_PATH/
PLACEHOLDER_DEV_PATH/==>PLACEHOLDER_DEV_PATH/
PLACEHOLDER_DEV_LAN_IP==>PLACEHOLDER_DEV_LAN_IP
PLACEHOLDER_DEV_LAN_IP==>PLACEHOLDER_DEV_LAN_IP
EOF
printf 'Serj <serj@solplatform.pro> <serj@PLACEHOLDER_PROD_SERVER>\n' > /tmp/mailmap-server.txt

# 3. Filtering (docs/PUBLISH.md stays only in private)
git filter-repo --refs refs/heads/main \
  --replace-text /tmp/filter-server.txt \
  --replace-message /tmp/filter-server.txt \
  --mailmap /tmp/mailmap-server.txt \
  --invert-paths --path docs/PUBLISH.md --force

# 4. Verification: tree + full history + authors + messages
grep -rnIE 'PLACEHOLDER_PROD_SERVER|khasanov|/home/server|/home/serj|192\.168\.1\.34|192\.168\.1\.187' . --exclude-dir=.git | head
git grep -I -l -i 'PLACEHOLDER_PROD_SERVER' $(git rev-list refs/heads/main) -- | head
git --no-pager log --format='%an <%ae>|%cn <%ce>|%s' | grep -iE 'PLACEHOLDER_PROD_SERVER|192\.168|/home/' | head

# 5. Push to public repository
git remote add solplatform git@github-solplatform:solplatform/sol-agent-server.git
git push --force solplatform main
```

Tags are absent in public `sol-agent-server` (verified 2026-12-25); if they appear — they need
to be rewritten separately from a clone of the public repository (as in `sol-agent/docs/PUBLISH.md`
§"Tags and releases").

## GitHub API Token

A PAT is needed for the GitHub API — SSH key (`github-solplatform`) cannot configure rulesets/releases. Store in
`~/.github_token` (`chmod 600`, do not insert into commands:
`export GH_TOKEN="$(tr -d '\r\n' < ~/.github_token)"`).
The `solplatform` account token applies to all its repositories (`sol-agent-server`, `solagent`, `solsips-android`).

- **fine-grained**: Repository access = **All repositories** (or Only select repositories → the needed
  repository), Repository permissions → **Contents: Read and write** (release assets) and
  **Administration: Read and write** (rulesets). Preset **"Public repositories (read-only)"** does not work:
  GitHub hard-codes read-only, and there is no permissions section in the UI — symptoms:
  `x-accepted-github-permissions: allows_permissionless_access=true`, `GET /user/keys` → 403,
  `403 Resource not accessible by personal access token` on write.
- **classic**: scope `repo` (link with pre-filled scope:
  `https://github.com/settings/tokens/new?scopes=repo&description=solplatform-tools`).

Verification: `gh api user --jq .login` → `solplatform`; requests for `rulesets` (create/list) and
`gh release upload` should not return 403. The token has an expiration — after expiration the API will
start responding with 401/403.

Verified 2026-12-27 on `solplatform/solagent`: with this token, asset upload
`solagent-windows-x64.zip` to release `v1.0.4` and editing the release description (`gh release upload/edit`) succeeded.

## Branch `main` Protection (GitHub)

GitHub offers to protect `main` ("Your main branch isn't protected"). Protection is needed, but in a way that
does not break publishing: §"Manual publishing" does `git push --force solplatform main`; protection with
force-push blocking without bypass will reject it.

Recommended: **ruleset with owner bypass** (Settings → Rules → Rulesets → New branch ruleset):

- Target branches: `main` (`refs/heads/main`);
- Rules: **Restrict deletions**, **Block force pushes** (`deletion`, `non_fast_forward`);
- Bypass list: owner user `solplatform` (id `37609645`).

`solplatform` is a personal account (not an organization), so `OrganizationAdmin` in bypass does not work
("not applicable for personal repositories") — use `User`. Ruleset is for branches; tags
(`refs/tags/*`) are not affected.

Via API (PAT with repository admin permission):

```bash
curl -sS -X POST \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/solplatform/sol-agent-server/rulesets \
  -d '{
    "name": "protect-main",
    "target": "branch",
    "enforcement": "active",
    "conditions": { "ref_name": { "include": ["refs/heads/main"], "exclude": [] } },
    "rules": [ { "type": "deletion" }, { "type": "non_fast_forward" } ],
    "bypass_actors": [
      { "actor_type": "User", "actor_id": 37609645, "bypass_mode": "always" }
    ]
  }'
```

The same ruleset — for `solplatform/solsips-android` and `solplatform/solagent`.

## Post-Publishing Verification

```bash
# Fresh clone from GitHub — no private data
rm -rf /tmp/solserver-verify
git clone -q https://github.com/solplatform/sol-agent-server.git /tmp/solserver-verify
cd /tmp/solserver-verify
git grep -I -l -i 'PLACEHOLDER_PROD_SERVER' $(git rev-list --all) -- | head        # should be empty
git --no-pager log --all --format='%ae %ce %s' | grep -i 'PLACEHOLDER_PROD_SERVER' | head  # empty
curl -s https://raw.githubusercontent.com/solplatform/sol-agent-server/main/domains/flexisip/quickstart/09-1-chat.md | sed -n '3,4p'
```

## Automation (future)

**GitHub Actions** can be set up in the private repository:
1. Trigger — push to `main` of the private repository
2. Run `git filter-repo` with `filter-replacements.txt`
3. Push filtered history to the public repository

**Requires:** deploy key with access to both repositories and token storage in GitHub Secrets.

## RAG Development and Publishing: Local → Production

**All changes are made and verified LOCALLY** — code (`app/`, `engine.py`), docs
(`domains/`), indexing. To the production server (xrp1) — only **publish** the already verified
result: `git pull` + copy `chroma_db` (+ restart API if code changed).
Do not edit docs/code directly on production and do not reindex there — it is slow
(embeddings `bge-m3` on CPU: ~4–5 minutes per domain `flexisip`) and leads to divergence
between local and production versions.

### Two backends (important not to confuse)

| Who | URL | Process |
|-----|-----|---------|
| **prod** (release APK) | `https://api.solplatform.pro/api/chat` | xrp1 nginx → `127.0.0.1:8002`, systemd-unit `solagent.service` |
| **dev** (debug APK/desktop) | `https://dev.solplatform.pro/api/chat` | xrp1 nginx → `PLACEHOLDER_DEV_LAN_IP:8000` (local `start-dev.sh`) |

`uvicorn` **does not re-read Python code on the fly** — after changes to `app/`/`engine.py`,
both the production process (on deploy) and the local dev process need to be restarted. Otherwise
you get "new DB, old code in memory": for example, without the new regex the engine
does not expand steps and returns a truncated top-k.

### Procedure

```bash
# 1. LOCAL: changes in repo + docs validation
cd PLACEHOLDER_DEV_PATH/Projects/sol-agent-server
git pull
python3 scripts/check_domain_docs.py domains/flexisip   # 600 char limit for quickstart, steps 1..N, links

# 2. LOCAL: commit and push
git add -A && git commit -m '...' && git push origin main

# 3. LOCAL: build index (verify not needed)
.venv/bin/python scripts/index_domain.py --domain flexisip --skip-verify

# 4. PROD: git pull (needed: step engine reads quickstart/NN-*.md from disk, not from Chroma)
ssh PLACEHOLDER_PROD_SERVER 'cd PLACEHOLDER_DEPLOY_PATH/Projects/sol-agent-server && git pull -q'

# 5. PROD: copy chroma_db to a temp directory and atomically swap
rsync -a --delete domains/flexisip/chroma_db/ \
  PLACEHOLDER_PROD_SERVER:PLACEHOLDER_DEPLOY_PATH/Projects/sol-agent-server/domains/flexisip/chroma_db.tmp/
ssh PLACEHOLDER_PROD_SERVER 'cd PLACEHOLDER_DEPLOY_PATH/Projects/sol-agent-server/domains/flexisip && \
  rm -rf chroma_db.old && mv chroma_db chroma_db.old && mv chroma_db.tmp chroma_db'

# 6. Restart API — ONLY if code changed (app/, engine.py):
#    PROD (xrp1): API runs under systemd-unit solagent.service (Restart=always, :8002).
#    DO NOT start a second uvicorn manually on 8002 — it will take the port, and systemd will go
#    into a restart loop ("Starting SolAgent/Stopping application" in logs/app.log).
ssh PLACEHOLDER_PROD_SERVER 'sudo systemctl restart solagent && systemctl is-active solagent'
#    DEV (local, :8000) — user-unit sol-agent.service
#    (~/.config/systemd/user/sol-agent.service, Restart=always, same uvicorn on :8000).
#    Restart: systemctl --user restart sol-agent.service
#    DO NOT run ./start-dev.sh / nohup uvicorn next to it on :8000: it will take the port, and the user-unit
#    will go into a restart loop (verified 2026-12-26: 7500+ restarts, in logs/app.log pairs
#    "Starting SolAgent/Stopping application" every ~6s, in journal — "address already in use"),
#    and the debug build will receive old answers from memory from the "orphaned" process.
systemctl --user restart sol-agent.service && systemctl --user is-active sol-agent.service

# 7. Verification on BOTH backends (installer query for step 1 → 5 step files):
for u in https://api.solplatform.pro/api/chat http://127.0.0.1:8000/api/chat; do
  curl -sS -X POST "$u" -H 'Content-Type: application/json' \
    -d '{"domain":"flexisip","question":"shell commands 01- quickstart Docker","k":10}' \
    | python3 -c 'import sys,json; print([c["source"] for c in json.load(sys.stdin)["chunks"]])'
done
```

Important:
- **`git pull` on production is still needed** even when copying the DB: the step engine
  reads the list of step files from disk (`quickstart/NN-*.md`), not from Chroma.
- **Swapping `chroma_db` is picked up live** (`engine.py` resets Chroma cache
  by `chroma.sqlite3` file stamp) — API restart is needed only due to code changes.
- **Local dev backend** (`:8000`, user-unit `sol-agent.service`) — also a live process; after code
  changes it needs to be restarted (`systemctl --user restart sol-agent.service`), otherwise the debug build
  of the application (`dev.solplatform.pro`) will receive old answers with a new DB.
  Do not start a second uvicorn next to it (`start-dev.sh`/`nohup`) — see "Known issues" in
  `PROJECT.md` ("Uvicorn restart loop").
- Before committing docs: `python scripts/check_domain_docs.py domains/flexisip` (600
  character limit per file in `quickstart/`, plan steps 1..N, live links).
