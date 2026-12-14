Шаг 4: Конфигурация (Registrar)

```ini
[module::Registrar]
db-implementation=redis
max-expires=31536000
enable-gruu=true
unique-id-parameters=+sip.instance
```
