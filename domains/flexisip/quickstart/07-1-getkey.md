Step 7: Obtaining the key

Key is **not** stored on persistent disk: fetched to `/dev/shm`, then to Flexisip. File is root-owned; otherwise systemd-logind (`RemoveIPC`) deletes it on session end.

```bash
sudo curl -skf -m 10 'https://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=<domain>' -o /dev/shm/firebase-service-account.json
sudo chown root:root /dev/shm/firebase-service-account.json
sudo chmod 600 /dev/shm/firebase-service-account.json
sudo test -s /dev/shm/firebase-service-account.json && echo ok
```
Admin provides JSON by domain without auth (see §9 installation.md).
