Шаг 8: checkCommand (installer)

```bash
[ -x /usr/sbin/ufw ] && sudo ufw status|grep -qw active && getent hosts <domain>
```

Exit code 0 — UFW установлен и активен, A-запись `<domain>` резолвится. `/usr/sbin` нет в PATH non-root SSH — проверяем файл (`-x`), а не `command -v`; если ufw нет — «не достигнуто» и установщик поставит UFW.
