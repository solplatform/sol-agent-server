Step 7: project_number
```bash
sudo tee /tmp/fb-project-number.py >/dev/null <<'PY'
import json,urllib.request as u
from google.auth.transport.requests import Request as R
import google.oauth2.service_account as sa
p='/dev/shm/firebase-service-account.json'
d=json.load(open(p))
c=sa.Credentials.from_service_account_file(p,scopes=['https://www.googleapis.com/auth/firebase'])
c.refresh(R())
q=u.Request(f'https://firebase.googleapis.com/v1beta1/projects/{d["project_id"]}',headers={'Authorization':'Bearer '+c.token})
print(json.load(u.urlopen(q,timeout=10))['projectNumber'])
PY
```
