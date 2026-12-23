# Шаг 3: Redis (Registrar)

Installation step 3 of 9 for Flexisip exchange node: Redis registrar. This is step 3 of 9. Installation plan step by step.
Запуск Redis как registrar для Flexisip.

Redis — только `127.0.0.1` (6379 наружу не публиковать), named volume `xmobile-redis-data` + AOF: в нём bindings аккаунтов и `fs:conference-focus@<domain>`, без персистентности рестарт = потеря регистраций и групп (404).

## Разделы

- [03-1: Запуск контейнера](03-1-run.md)
- [03-2: Проверка](03-2-check.md)
- [03-3: checkCommand (installer)](03-3-checkcommand.md)
