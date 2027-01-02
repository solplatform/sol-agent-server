# Step 3: Redis (Registrar)

Installation step 3 of 9 for Flexisip exchange node: Redis registrar. This is step 3 of 9. Installation plan step by step.
Run Redis as registrar for Flexisip.

Redis — only `127.0.0.1` (do not expose 6379 externally), named volume `xmobile-redis-data` + AOF: it stores account bindings and `fs:conference-focus@<domain>`, without persistence a restart means loss of registrations and groups (404).

## Sections

- [03-1: Run Container](03-1-run.md)
- [03-2: Verification](03-2-check.md)
- [03-3: checkCommand (installer)](03-3-checkcommand.md)
