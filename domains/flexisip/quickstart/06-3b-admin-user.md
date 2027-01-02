Step 6: xmobile-admin Administrator

Login `admin`, password `<admin-password>` (for xmobile-admin and SolSIP client), domain `<domain>`:

```bash
sudo mysql xmobile_sip <<SQL
INSERT INTO accounts (domain, login, password, role, can_create_admins, can_grant_admin_create)
VALUES ('<domain>','admin',MD5('admin:<domain>:<admin-password>'),'admin',1,1)
ON DUPLICATE KEY UPDATE password=MD5('admin:<domain>:<admin-password>'), algorithm='MD5', role='admin', owner_id=NULL, can_create_admins=1, can_grant_admin_create=1, activated=1, deleted_at=NULL;
SQL
sudo touch /opt/xmobile/admin/.admin_created
```
