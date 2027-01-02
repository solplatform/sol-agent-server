Step 2: checkCommand (installer)

```bash
sudo mysql -Nse 'SELECT 1 FROM accounts' xmobile_sip
```

Exit code 0 — MySQL responds and the `xmobile_sip.accounts` table is accessible, step can be skipped.
