# Конфигурация Flexisip

## Основной файл

Конфигурация находится в /etc/flexisip/flexisip.conf

## Основные секции

### [core]

- \`\`instance_name\`\` — имя инстанса (по умолчанию: flexisip)
- \`\`debug\`\` — включить отладочный режим (true/false)
- \`\`listen_port\`\` — порт SIP (по умолчанию: 5060)

### [presence]

- \`\`enabled\`\` — включить presence (true/false)
- \`\`storage_backend\`\` — хранилище (sqlite, mysql)

### [authentication]

- \`\`backend\`\` — бэкенд аутентификации (sqlite, mysql, ldap)
- \`\`sqlite_db_path\`\` — путь к базе SQLite

## Пример конфига

\`\`\`ini
[core]
instance_name = my-flexisip
listen_port = 5060

[presence]
enabled = true
storage_backend = sqlite

[authentication]
backend = sqlite
sqlite_db_path = /var/lib/flexisip/auth.db
\`\`\`

## Применение изменений

\`\`\`bash
systemctl reload flexisip
\`\`\`
