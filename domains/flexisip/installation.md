# Установка Flexisip

## Системные требования

- Ubuntu 20.04 или новее
- 2 ГБ RAM минимум
- 1 ядро CPU

## Шаги установки

1. Добавьте репозиторий:

\`\`\`bash
apt-add-repository ppa:flexisip/release
apt update
\`\`\`

2. Установите пакет:

\`\`\`bash
apt install flexisip
\`\`\`

3. Запустите сервис:

\`\`\`bash
systemctl enable flexisip
systemctl start flexisip
\`\`\`

## Проверка

\`\`\`bash
systemctl status flexisip
curl http://localhost:8080/
\`\`\`
