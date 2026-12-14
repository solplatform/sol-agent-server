Шаг 2: Создание таблиц (admin_sessions)

```bash
sudo mysql xmobile_sip <<'SQL'
CREATE TABLE IF NOT EXISTS admin_sessions (
  token CHAR(64) NOT NULL,
  account_id BIGINT UNSIGNED NOT NULL,
  expires_at DATETIME(3) NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (token),
  KEY idx_account (account_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
SQL
```
