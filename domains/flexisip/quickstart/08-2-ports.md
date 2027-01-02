Step 8: Port verification

```bash
ss -tlnp | grep -E '5060|5061|8092|6065' || true
ss -tlnp | grep 6379   # should be 127.0.0.1:6379, NOT 0.0.0.0
ss -ulnp | grep -E '3478|5060' || true
sudo docker ps --format '{{.Names}} {{.Status}}' | grep -E 'flexisip|redis' || true
sudo ufw status numbered
```

Ports should be listening locally and open in the provider's security group. Do NOT expose `6379` (redis) and `3306` (mysql) externally: redis without a password → RCE/miner.
