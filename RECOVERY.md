# Recovery & Rollback Procedures

1. **Remove AC001 Router Manager only**:
   ```sh
   sh /var/app/zyextend/uninstall.sh
   ```
   Unmounts `/usr/shared/web/cgi-bin/menu.json`, stops `/tmp/zyextend_httpd.pid`, removes `# BEGIN_ZYEXTEND_UI` from `/var/config/run_test.sh`, and deletes `/var/app/zyextend`.
2. **Revert to Pre-Repeater Unlocked Stock State**:
   - Remove `# BEGIN_REPEATER` from `/var/config/run_test.sh` and restore `backups/pre-repeater/config-pre-repeater.cfg` via the stock UI.
3. **Revert to Factory-Reset Original Stock State**:
   - `rm -f /var/config/run_test.sh` and restore `backups/original/config-original.cfg`.
