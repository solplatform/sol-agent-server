Шаг 2: Создание таблиц (accounts, часть 2)

```bash
cat >> /tmp/acc.sql <<'SQL'
  comment VARCHAR(512) NOT NULL DEFAULT '',
  activated TINYINT(1) NOT NULL DEFAULT 1,
  deleted_at DATETIME(3) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id),
  UNIQUE KEY uq_login_domain (login, domain),
  KEY idx_owner (owner_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
SQL
sudo mysql xmobile_sip < /tmp/acc.sql && rm -f /tmp/acc.sql
```
