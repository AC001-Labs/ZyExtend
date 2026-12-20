# Recovery & Rollback Procedures

1. **Switch Web UI back to Legacy Zyxel on `80`/`443` (keep ZyExtend on `:8443`)**:
   ```sh
   sh /var/app/zyextend/bin/zyextend_migrate.sh --rollback
   ```
2. **Completely Uninstall ZyExtend (keep SSH & stock UI unlock)**:
   ```sh
   sh /var/app/zyextend/uninstall.sh
   ```
   Unmounts `menu.json` and stock `mini_httpd` overrides, kills ZyExtend daemons, removes `# BEGIN_ZYEXTEND_UI` from `/var/config/run_test.sh`, restores stock `80`/`443`, and removes `/var/app/zyextend`.
3. **Revert Router to Original Stock Configuration**:
   - Remove `/var/config/run_test.sh` over SSH (`rm -f /var/config/run_test.sh`) to disable boot hooks.
   - Upload your saved `./backups/backup-YYYYMMDD-HHMMSS/config-original.cfg` via Legacy Zyxel UI (`Backup/Restore`), OR hold the physical **Reset** button for `>= 10 seconds` to reset NVRAM to clean factory stock (`192.168.1.1`, SSH closed).
   - If you ever reinstall after a factory reset, simply run `python setup_zyextend.py` again over Ethernet.
