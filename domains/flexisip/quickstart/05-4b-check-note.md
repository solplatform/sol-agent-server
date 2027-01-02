Step 5: Check (recommendations)

> **Note:** If Coturn is already installed — do not overwrite `turnserver.conf` without a backup; check `external-ip` and `listening-port`:
> ```bash
> sudo cp /etc/turnserver.conf /etc/turnserver.conf.bak
> # ... make changes ...
> sudo systemctl restart coturn
> ```
