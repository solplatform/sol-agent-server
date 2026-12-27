# Публикация (Two-Repo Model)

Проект использует **два репозитория**: приватный (источник истины) и публичный (очищенная копия).

## Репозитории

| Remote | URL | Доступ | Назначение |
|--------|-----|--------|------------|
| **origin** | `github.com:xrpchange/sol-agent-server.git` | Закрытый | Разработка, CI/CD, приватные данные |
| **solplatform** | `github.com:solplatform/sol-agent-server.git` | Открытый | Публичная документация и код |

## Почему два репозитория?

**Не можно** использовать один репозиторий с двумя remote:
- Приватные данные (пароли, ключи, внутренние адреса) попадут в публичный репозиторий
- Замена на плейсхолдеры постфактум не удалит данные из истории
- Даже с `git filter-repo` в публичном репозитории останутся старые коммиты

**Решение:** два **независимых** репозитория с независимыми историями. Публичный — «очищенная копия».

## Схема публикации

```
Приватный репозиторий (xrpchange/sol-agent-server)
    │
    │  git clone git@github.com:xrpchange/sol-agent-server.git
    │
    ▼
Временная копия (/tmp/sol-agent-server-publish)
    │
    │  git filter-repo --replace-text /tmp/filter-server.txt \
    │    --replace-message /tmp/filter-server.txt \
    │    --mailmap /tmp/mailmap-server.txt \
    │    --invert-paths --path docs/PUBLISH.md
    │  (удаляет: IP, hostnames, пути, URL, email авторов, сообщения коммитов, docs/PUBLISH.md)
    │
    ▼
Публичный репозиторий (solplatform/sol-agent-server)
    │
    │  git push solplatform main --force
```

## Замена приватных данных

`git-filter-repo --replace-text` по умолчанию трактует строку как **литерал** (регэксп — только с
префиксом `regex:`), поэтому точки **не экранируются**. Порядок важен: длинные строки раньше коротких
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

Тот же файл передаётся в `--replace-message` — иначе `PLACEHOLDER_PROD_SERVER` остаётся в **сообщениях
коммитов**.

Авторы/коммиттеры (`--mailmap`, файл `mailmap.txt`) — email `serj@PLACEHOLDER_PROD_SERVER` тоже содержит
приватный домен:

```
Serj <serj@solplatform.pro> <serj@PLACEHOLDER_PROD_SERVER>
```

**Приватные данные, которые заменяются:**
- Локальные IP (`PLACEHOLDER_DEV_LAN_IP`, `PLACEHOLDER_DEV_LAN_IP`)
- hostname продакшен-сервера (`PLACEHOLDER_PROD_SERVER`, `PLACEHOLDER_SCRIPT_DOWNLOAD_URL`, голое `PLACEHOLDER_PROD_SERVER`, `PLACEHOLDER_PROD_SERVER`)
- абсолютные пути на сервере (`PLACEHOLDER_DEPLOY_PATH/...`, `PLACEHOLDER_DEPLOY_PATH/...`, `PLACEHOLDER_DEV_PATH/...`)
- localhost-порты админки (`PLACEHOLDER_ADMIN_HOST`)
- email авторов коммитов (`serj@PLACEHOLDER_PROD_SERVER` → `Serj <serj@solplatform.pro>`)

**Остаётся** (публичная информация):
- Документация по установке Flexisip
- Код приложения (`app/`)
- Скрипты индексации
- Примеры конфигов (`.env.example`)

`docs/PUBLISH.md` хранится **в приватном репозитории** (как в `sol-agent`), но в публичный не попадает:
при фильтрации исключается через `--invert-paths --path docs/PUBLISH.md` (см. §«Ручная публикация»).

## Ручная публикация (проверено 2026-12-25)

```bash
# 1. Клон приватного репозитория
cd /tmp && rm -rf sol-agent-server-publish
git clone git@github.com:xrpchange/sol-agent-server.git sol-agent-server-publish
cd sol-agent-server-publish

# 2. Подстановки + mailmap (литералы, без экранирования точек)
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

# 3. Фильтрация (docs/PUBLISH.md остаётся только в приватном)
git filter-repo --refs refs/heads/main \
  --replace-text /tmp/filter-server.txt \
  --replace-message /tmp/filter-server.txt \
  --mailmap /tmp/mailmap-server.txt \
  --invert-paths --path docs/PUBLISH.md --force

# 4. Проверка: дерево + вся история + авторы + сообщения
grep -rnIE 'PLACEHOLDER_PROD_SERVER|khasanov|/home/server|/home/serj|192\.168\.1\.34|192\.168\.1\.187' . --exclude-dir=.git | head
git grep -I -l -i 'PLACEHOLDER_PROD_SERVER' $(git rev-list refs/heads/main) -- | head
git --no-pager log --format='%an <%ae>|%cn <%ce>|%s' | grep -iE 'PLACEHOLDER_PROD_SERVER|192\.168|/home/' | head

# 5. Push в публичный репозиторий
git remote add solplatform git@github-solplatform:solplatform/sol-agent-server.git
git push --force solplatform main
```

Тегов в публичном `sol-agent-server` нет (проверено 2026-12-25); если появятся — их нужно
переписывать отдельно из клона публичного репозитория (как в `sol-agent/docs/PUBLISH.md`
§«Теги и релизы»).

## Токен для GitHub API

SSH-ключом (`github-solplatform`) ruleset/релизы не настроить — для API нужен PAT. Хранить в
`~/.github_token` (`chmod 600`, в команды не вставлять:
`export GH_TOKEN="$(tr -d '\r\n' < ~/.github_token)"`).
Токен аккаунта `solplatform` действует на все его репозитории (`sol-agent-server`, `solagent`, `solsips-android`).

- **fine-grained**: Repository access = **All repositories** (или Only select repositories → нужный
  репозиторий), Repository permissions → **Contents: Read and write** (ассеты релизов) и
  **Administration: Read and write** (rulesets). Пресет **«Public repositories (read-only)»** не подходит:
  GitHub жёстко фиксирует read-only, и раздела с правами в UI нет — симптомы:
  `x-accepted-github-permissions: allows_permissionless_access=true`, `GET /user/keys` → 403,
  `403 Resource not accessible by personal access token` на записи.
- **classic**: scope `repo` (ссылка с предзаполненным scope:
  `https://github.com/settings/tokens/new?scopes=repo&description=solplatform-tools`).

Проверка: `gh api user --jq .login` → `solplatform`; запросы `rulesets` (создание/список) и
`gh release upload` не должны давать 403. У токена есть срок действия — после истечения API начнёт
отвечать 401/403.

Проверено 2026-12-27 на `solplatform/solagent`: с этим токеном прошли заливка ассета
`solagent-windows-x64.zip` в релиз `v1.0.4` и правка описания релиза (`gh release upload/edit`).

## Защита ветки `main` (GitHub)

GitHub предлагает защитить `main` («Your main branch isn't protected»). Защищать стоит, но так, чтобы
не сломать публикацию: §«Ручная публикация» делает `git push --force solplatform main`; защита с
блокировкой force-push без bypass его отклонит.

Рекомендуется **ruleset с bypass владельца** (Settings → Rules → Rulesets → New branch ruleset):

- Target branches: `main` (`refs/heads/main`);
- Rules: **Restrict deletions**, **Block force pushes** (`deletion`, `non_fast_forward`);
- Bypass list: пользователь-владелец `solplatform` (id `37609645`).

`solplatform` — личный аккаунт (не организация), поэтому `OrganizationAdmin` в bypass не подходит
(«not applicable for personal repositories») — используется `User`. Ruleset — про ветки; теги
(`refs/tags/*`) он не трогает.

Через API (PAT с правом на администрирование репозитория):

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

Тот же ruleset — для `solplatform/solsips-android` и `solplatform/solagent`.

## Проверка после публикации

```bash
# Свежий клон с GitHub — ничего приватного
rm -rf /tmp/solserver-verify
git clone -q https://github.com/solplatform/sol-agent-server.git /tmp/solserver-verify
cd /tmp/solserver-verify
git grep -I -l -i 'PLACEHOLDER_PROD_SERVER' $(git rev-list --all) -- | head        # должно быть пусто
git --no-pager log --all --format='%ae %ce %s' | grep -i 'PLACEHOLDER_PROD_SERVER' | head  # пусто
curl -s https://raw.githubusercontent.com/solplatform/sol-agent-server/main/domains/flexisip/quickstart/09-1-chat.md | sed -n '3,4p'
```

## Автоматизация (в будущем)

Возможна настройка **GitHub Actions** в приватном репозитории:
1. Триггер — пуш в `main` приватного репозитория
2. Запуск `git filter-repo` с `filter-replacements.txt`
3. Push отфильтрованной истории в публичный репозиторий

**Требует:** деплой-ключ с доступом к обоим репозиториям и хранение токенов в GitHub Secrets.

## Разработка и публикация RAG: локально → прод

**Все изменения делаются и проверяются ЛОКАЛЬНО** — код (`app/`, `engine.py`), доки
(`domains/`), индексация. На прод-сервер (xrp1) — только **публикация** уже проверенного
результата: `git pull` + копирование `chroma_db` (+ рестарт API, если менялся код).
Не редактировать доки/код прямо на проде и не переиндексировать там — это медленно
(эмбеддинги `bge-m3` на CPU: ~4–5 минут на домен `flexisip`) и приводит к расхождению
локальной и продовой версий.

### Два бэкенда (важно не путать)

| Кто | URL | Процесс |
|-----|-----|---------|
| **prod** (release APK) | `https://api.solplatform.pro/api/chat` | xrp1 nginx → `127.0.0.1:8002`, systemd-юнит `solagent.service` |
| **dev** (debug APK/desktop) | `https://dev.solplatform.pro/api/chat` | xrp1 nginx → `PLACEHOLDER_DEV_LAN_IP:8000` (локальный `start-dev.sh`) |

`uvicorn` **не перечитывает Python-код на ходу** — после правок `app/`/`engine.py`
перезапускать нужно и прод-процесс (при деплое), и локальный dev-процесс. Иначе
получается «БД новая, а код в памяти старый»: например, без нового regex движок
не разворачивает шаг и отдаёт обрезанный top-k.

### Порядок

```bash
# 1. ЛОКАЛЬНО: правки в репозитории + валидация доков
cd PLACEHOLDER_DEV_PATH/Projects/sol-agent-server
git pull
python3 scripts/check_domain_docs.py domains/flexisip   # лимит 600 симв. quickstart, шаги 1..N, ссылки

# 2. ЛОКАЛЬНО: коммит и push
git add -A && git commit -m '...' && git push origin main

# 3. ЛОКАЛЬНО: собрать индекс (verify не нужен)
.venv/bin/python scripts/index_domain.py --domain flexisip --skip-verify

# 4. PROD: git pull (нужен: движок шагов читает quickstart/NN-*.md с диска, а не из Chroma)
ssh PLACEHOLDER_PROD_SERVER 'cd PLACEHOLDER_DEPLOY_PATH/Projects/sol-agent-server && git pull -q'

# 5. PROD: скопировать chroma_db во временный каталог и атомарно подменить
rsync -a --delete domains/flexisip/chroma_db/ \
  PLACEHOLDER_PROD_SERVER:PLACEHOLDER_DEPLOY_PATH/Projects/sol-agent-server/domains/flexisip/chroma_db.tmp/
ssh PLACEHOLDER_PROD_SERVER 'cd PLACEHOLDER_DEPLOY_PATH/Projects/sol-agent-server/domains/flexisip && \
  rm -rf chroma_db.old && mv chroma_db chroma_db.old && mv chroma_db.tmp chroma_db'

# 6. Рестарт API — ТОЛЬКО если менялся код (app/, engine.py):
#    PROD (xrp1): API работает под systemd-юнитом solagent.service (Restart=always, :8002).
#    НЕ запускать второй uvicorn вручную на 8002 — он займёт порт, и systemd уйдёт
#    в цикл рестартов («Запуск SolAgent/Остановка приложения» в logs/app.log).
ssh PLACEHOLDER_PROD_SERVER 'sudo systemctl restart solagent && systemctl is-active solagent'
#    DEV (локально, :8000) — user-юнит sol-agent.service
#    (~/.config/systemd/user/sol-agent.service, Restart=always, тот же uvicorn на :8000).
#    Перезапуск: systemctl --user restart sol-agent.service
#    НЕ запускать рядом ./start-dev.sh / nohup uvicorn на :8000: он займёт порт, и user-юнит
#    уйдёт в цикл рестартов (проверено 2026-12-26: 7500+ рестартов, в logs/app.log пары
#    «Запуск SolAgent/Остановка приложения» каждые ~6 с, в journal — «address already in use»),
#    а debug-сборка будет получать старые ответы из памяти «осиротевшего» процесса.
systemctl --user restart sol-agent.service && systemctl --user is-active sol-agent.service

# 7. Проверка на ОБОИХ бэкендах (запрос установщика для шага 1 → 5 файлов шага):
for u in https://api.solplatform.pro/api/chat http://127.0.0.1:8000/api/chat; do
  curl -sS -X POST "$u" -H 'Content-Type: application/json' \
    -d '{"domain":"flexisip","question":"shell commands 01- quickstart Docker","k":10}' \
    | python3 -c 'import sys,json; print([c["source"] for c in json.load(sys.stdin)["chunks"]])'
done
```

Что важно:
- **`git pull` на проде всё равно нужен** даже при копировании БД: движок для шагов
  читает список файлов шага с диска (`quickstart/NN-*.md`), а не из Chroma.
- **Подмена `chroma_db` подхватывается на горячую** (`engine.py` сбрасывает кэш Chroma
  по stamp файла `chroma.sqlite3`) — рестарт API нужен только из-за изменения кода.
- **Локальный dev-бэкенд** (`:8000`, user-юнит `sol-agent.service`) — тоже живой процесс; после правок
  кода его надо перезапускать (`systemctl --user restart sol-agent.service`), иначе debug-сборка
  приложения (`dev.solplatform.pro`) будет получать старые ответы при новой БД.
  Не поднимать рядом второй uvicorn (`start-dev.sh`/`nohup`) — см. «Известные проблемы» в
  `PROJECT.md` («Цикл рестартов uvicorn»).
- Перед коммитом доков: `python scripts/check_domain_docs.py domains/flexisip` (лимит
  600 символов на файл в `quickstart/`, шаги плана 1..N, живые ссылки).
