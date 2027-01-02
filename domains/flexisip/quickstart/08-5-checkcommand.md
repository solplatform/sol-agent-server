Step 8: checkCommand (installer)

```bash
[ -x /usr/sbin/ufw ] && sudo ufw status|grep -qw active && getent hosts <domain>
```

Exit code 0 — UFW is installed and active, A-record `<domain>` resolves. `/usr/sbin` is not in PATH for non-root SSH — we check the file (`-x`) rather than `command -v`; if ufw is missing — "not reached" and the installer will install UFW.
