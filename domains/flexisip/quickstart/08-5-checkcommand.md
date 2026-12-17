Шаг 8: checkCommand (installer)

```bash
ss -tlnp | grep -qE ':(5060|5061|8092)'
```

Exit code 0 — порты Flexisip/admin слушают, шаг можно пропустить.
