# Устранение неполадок Flexisip

## Сервис не запускается

Если \`\`systemctl start flexisip\`\` не работает:

1. Проверьте логи:
\`\`\`bash
journalctl -u flexisip -n 50 --no-pager
\`\`\`

2. Проверьте права на конфиг:
\`\`\`bash
ls -la /etc/flexisip/flexisip.conf
\`\`\`

3. Проверьте конфигурацию:
\`\`\`bash
flexisip -t
\`\`\`

## Ошибка "Address already in use"

Порт 5060 занят другим сервисом:

\`\`\`bash
ss -tlnp | grep 5060
\`\`\`

Решение: измените \`\`listen_port\`\` в конфиге на другой порт.

## Проблемы с регистрацией пользователей

1. Проверьте базу аутентификации:
\`\`\`bash
sqlite3 /var/lib/flexisip/auth.db "SELECT * FROM users;"
\`\`\`

2. Проверьте лог:
\`\`\`bash
tail -f /var/log/flexisip/flexisip.log
\`\`\`

3. Убедитесь, что клиент использует правильный SIP URI:
\`\`\`
sip:user@your-domain.com
\`\`\`

## Проблемы с NAT

Если клиенты за NAT не могут принимать звонки:

1. Включите STUN:
\`\`\`ini
[nat]
stun_enabled = true
stun_server = stun.2talk.biz:3478
\`\`\`

2. Или включите ICE:
\`\`\`ini
[nat]
ice_enabled = true
\`\`\`
