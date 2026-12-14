Шаг 6: Systemd unit

- `ExecStart=/opt/xmobile/admin/xmobile-admin`
- `EnvironmentFile=…`
- User: `xmobile`
- `Restart=on-failure`

```bash
sudo systemctl enable --now xmobile-admin
```

> **Примечание:** Если xmobile-admin уже собран и запущен — не пересобирайте; проверьте версию (`xmobile-admin --version` или `/health`):
> ```bash
> curl -s http://PLACEHOLDER_ADMIN_HOST/health | python3 -m json.tool
> ```
