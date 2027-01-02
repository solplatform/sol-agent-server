Step 7: Verification

```bash
test -s /dev/shm/firebase-service-account.json && echo ok
```

Exit code 0 — the key file exists and is not empty, this step can be skipped.

> **Note:** If the file already exists — do not overwrite it; verify that it is not empty and `project_number` matches the Firebase account:
> ```bash
> sudo python3 -c "import json; d=json.load(open('/dev/shm/firebase-service-account.json')); print(d.get('project_id'), d.get('project_number'))"
> ```
