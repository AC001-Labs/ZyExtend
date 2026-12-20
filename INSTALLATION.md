# Installation & Upgrade Guide

For a fresh stock Zyxel PMG5617-R20B (`V100ACCU0b9_RC`), use the one-shot setup wizard:

```bash
python setup_zyextend.py
```

See [INSTALL_GUIDE.md](INSTALL_GUIDE.md) for the complete prompt-by-prompt walkthrough, Ethernet subnet-conflict protection (`--source-ip`), and post-reset recovery.

## Upgrading / Redeploying When SSH Is Already Enabled

If SSH access (`root`/`admin`) is already active on `<lan_ip>`:

```bash
python deploy.py --host <lan_ip> --user admin --port-mode 443
```

- Uploads files to `/var/app/zyextend/`.
- Dynamically detects `br0` IPv4, preserves existing `/var/app/zyextend/etc/auth.conf` (or sets password via `--ui-pass`), updates firewall rules, registers `# BEGIN_ZYEXTEND_UI` in `/var/config/run_test.sh`, and starts `mini_httpd` + `zyextend_watchdog.sh`.
- To uninstall cleanly without losing SSH: run `sh /var/app/zyextend/uninstall.sh` over SSH (or `sh /var/app/zyextend/bin/zyextend_migrate.sh --rollback` to return Legacy Zyxel UI to `80/443`).
