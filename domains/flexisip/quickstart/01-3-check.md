Step 1.3: Verification

```bash
sudo docker run --rm hello-world
docker compose version
docker --version
mysql --version
/usr/sbin/nginx -v
```

`nginx` is located in `/usr/sbin`, which is not in the PATH for non-root SSH sessions — call it by full path (or via `sudo`).
