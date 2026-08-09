# Database Backup Strategy for Shezad Enterprise ERP

## Critical Importance
ERP data is the lifeblood of your business. This document outlines backup procedures that **MUST** be implemented before going live with real business data.

---

## 1. Automated Daily Backups

### PostgreSQL Backup Script

Create `/usr/local/bin/backup_shezad_erp.sh`:

```bash
#!/bin/bash

# Configuration
DB_NAME="shezad_erp"
DB_USER="erp_user"
BACKUP_DIR="/var/backups/shezad_erp"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=30

# Create backup directory if it doesn't exist
mkdir -p $BACKUP_DIR

# Create compressed backup
pg_dump -U $DB_USER -h localhost $DB_NAME | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Remove backups older than retention period
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +$RETENTION_DAYS -delete

# Log the backup
echo "Backup completed: $DATE" >> $BACKUP_DIR/backup.log
```

Make it executable:
```bash
chmod +x /usr/local/bin/backup_shezad_erp.sh
```

### Cron Job for Daily Backups

Add to crontab (`crontab -e`):
```bash
# Daily backup at 2:00 AM
0 2 * * * /usr/local/bin/backup_shezad_erp.sh
```

---

## 2. Off-Site Backup Storage

### Option A: Cloud Storage (Recommended)

Upload backups to AWS S3, Google Cloud Storage, or Azure Blob:

```bash
# Example: AWS S3 upload
aws s3 cp /var/backups/shezad_erp/backup_$DATE.sql.gz s3://your-backup-bucket/shezad-erp/
```

### Option B: Remote Server

Use `rsync` to sync backups to a remote server:
```bash
rsync -avz /var/backups/shezad_erp/ user@remote-server:/backups/shezad_erp/
```

---

## 3. Backup Verification

### Weekly Restore Test

Create `/usr/local/bin/test_restore.sh`:
```bash
#!/bin/bash

# Get latest backup
LATEST_BACKUP=$(ls -t /var/backups/shezad_erp/backup_*.sql.gz | head -1)

# Restore to test database
gunzip -c $LATEST_BACKUP | psql -U erp_user -h localhost shezad_erp_test

# Verify row counts match production
echo "Restore test completed: $LATEST_BACKUP"
```

---

## 4. Disaster Recovery Plan

### In Case of Data Loss:

1. **Stop the application** to prevent further data corruption
   ```bash
   sudo systemctl stop gunicorn
   ```

2. **Identify the most recent valid backup**
   ```bash
   ls -lth /var/backups/shezad_erp/backup_*.sql.gz
   ```

3. **Restore the database**
   ```bash
   gunzip -c /var/backups/shezad_erp/backup_YYYYMMDD_HHMMSS.sql.gz | psql -U erp_user -h localhost shezad_erp
   ```

4. **Verify the restoration**
   - Check row counts in key tables
   - Test login functionality
   - Verify recent transactions

5. **Restart the application**
   ```bash
   sudo systemctl start gunicorn
   ```

6. **Document the incident**
   - What caused the data loss?
   - How much data was lost (time window)?
   - What could be improved?

---

## 5. Backup Monitoring

### Email Alerts for Failed Backups

Modify backup script to send alerts:
```bash
#!/bin/bash

# ... backup commands ...

if [ $? -ne 0 ]; then
    echo "Backup FAILED for shezad_erp on $(hostname)" | mail -s "URGENT: Backup Failure" admin@company.com
fi
```

### Monitoring Dashboard

Consider using monitoring tools like:
- **Prometheus + Grafana**: For backup metrics visualization
- **Nagios/Zabbix**: For alerting on backup failures
- **Datadog**: Cloud-based monitoring with alerting

---

## 6. Media Files Backup

Don't forget uploaded files (documents, images):

```bash
# Backup media directory
tar -czf /var/backups/shezad_erp/media_$DATE.tar.gz /path/to/media/

# Sync to cloud storage
aws s3 sync /path/to/media/ s3://your-backup-bucket/shezad-erp/media/
```

---

## 7. Backup Checklist

Before going live, verify:

- [ ] Automated daily backups configured
- [ ] Off-site backup storage configured
- [ ] Backup restoration tested successfully
- [ ] Alert system for failed backups working
- [ ] Disaster recovery plan documented
- [ ] Team trained on restoration procedures
- [ ] Media files included in backup strategy
- [ ] Backup encryption enabled (for sensitive data)
- [ ] Compliance requirements met (data retention laws)

---

## 8. Recommended Backup Schedule

| Backup Type | Frequency | Retention | Storage Location |
|-------------|-----------|-----------|------------------|
| Full Database | Daily | 30 days | Local + Cloud |
| Transaction Logs | Hourly | 7 days | Local |
| Media Files | Daily | 30 days | Cloud |
| Full System Image | Weekly | 4 weeks | Off-site |

---

## 9. Security Considerations

- **Encrypt backups** containing sensitive data
- **Restrict access** to backup files (chmod 600)
- **Use secure protocols** (SFTP, HTTPS) for off-site transfers
- **Test backup integrity** regularly
- **Document access credentials** securely (password manager)

---

## 10. Contact Information

Keep this information accessible:

- **Database Administrator**: [Name, Phone, Email]
- **System Administrator**: [Name, Phone, Email]
- **Backup Service Provider**: [Contact Details]
- **Cloud Storage Support**: [Contact Details]

---

**REMEMBER**: A backup is only as good as your last successful restore test. Test restores monthly!
