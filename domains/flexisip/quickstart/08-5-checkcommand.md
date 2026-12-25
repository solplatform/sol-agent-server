Шаг 8: checkCommand (installer)

```bash
command -v ufw >/dev/null 2>&1 && sudo ufw status|grep -qw active && getent hosts <domain>
```

Exit code 0 — UFW установлен и активен, A-запись `<domain>` резолвится. Если `ufw` ещё не установлен — проверка вернёт «не достигнуто» (не ошибку) и установщик поставит/настроит UFW и проверит порты.
