Step 4: Check

```bash
sudo docker logs xmobile-flexisip 2>&1 | tail -n 50
# expect Agent start / Listening, no fatal SOCI errors
```

Log for verification; step status is confirmed by `checkCommand` (container `running`).
