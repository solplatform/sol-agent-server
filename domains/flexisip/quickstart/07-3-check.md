Шаг 7: Проверка

```bash
test -s /dev/shm/firebase-service-account.json && echo ok
```

Exit code 0 — файл ключа существует и не пустой, шаг можно пропустить.

> **Примечание:** Если файл уже есть — не перезаписывайте; проверьте, что он не пустой и `project_number` совпадает с аккаунтом Firebase:
> ```bash
> sudo python3 -c "import json; d=json.load(open('/dev/shm/firebase-service-account.json')); print(d.get('project_id'), d.get('project_number'))"
> ```
