Шаг 9: Conference (группы, Встречи)

```bash
curl -fsSL -o /tmp/setup-conference.sh https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/flexisip/setup-conference.sh
sudo bash /tmp/setup-conference.sh <domain> <public-ip>
```

Контейнер `xmobile-flexisip-conference` (образ 1.2): `127.0.0.1:6064`, регистрирует `conference-focus` в Redis, state на volume.
