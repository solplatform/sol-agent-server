Шаг 2: checkCommand (installer)

```bash
sudo mysql -Nse 'SELECT 1 FROM accounts' xmobile_sip
```

Exit code 0 — MySQL отвечает и таблица `xmobile_sip.accounts` доступна, шаг можно пропустить.
