# Stage 1 · Ubuntu VM

Hagar Abdelkader · CET322

Windows browser → VirtualBox NAT port forward → Nginx → Gunicorn/Flask → PostgreSQL on the Ubuntu guest. VirtualBox provides the virtual hardware, Ubuntu runs the services, Nginx receives browser requests, and systemd starts and supervises the app. PostgreSQL stores the synthetic login events and quiz attempts on the VM disk. The password checker evaluates its input in the browser.

## Set up the VM

1. In VirtualBox, create a dedicated Ubuntu Server 24.04 LTS guest. Use 2 vCPUs, 3072 MiB RAM and a dynamically allocated 25 GiB disk as a starting configuration. Install the OpenSSH server during Ubuntu setup if you want to deploy from the Windows terminal. Record the actual settings and Ubuntu release for the report. [Ubuntu Server installation image](https://releases.ubuntu.com/24.04/)
2. Set Adapter 1 to NAT for package downloads. In the adapter's port forwarding settings, add TCP host `127.0.0.1:8080` → guest port `80`. For SSH, add TCP host `127.0.0.1:2222` → guest port `22`. Leave Guest IP blank for VirtualBox NAT with DHCP. Leave 5432 without a NAT forward.
3. Copy a clean checkout of the integrated repository to the guest, or clone it from inside Ubuntu. For a private checkout, transfer it over SSH without copying `.git`, `.env`, or credentials. Run the following from the checkout root.

```bash
sudo bash deployments/vm/install.sh
```

The installer copies the app and SQL to `/opt/trisentra`, installs dependencies, initializes both schemas and synthetic accounts, and sets up Nginx and systemd. It assumes a dedicated VM and replaces the default Nginx site. It preserves the database and generated files across repeat runs. PostgreSQL uses a restricted runtime role, and the setup runs locally as the PostgreSQL administrator. The generated runtime environment and demo passphrase live under `/etc/trisentra` with root-only permissions. The Nginx entry point uses HTTP on the Windows loopback port for this lab. For remote web access, configure HTTPS and set `TRISENTRA_SECURE_COOKIES=1`.

## Verify from Windows

Open `http://127.0.0.1:8080/login` and sign in as `demo-analyst`. Read the synthetic passphrase privately in Ubuntu with `sudo cat /etc/trisentra/demo-passphrase`.

- Make one controlled failed sign-in followed by a successful sign-in. Check both outcomes in Login Monitor.
- Open Password Checker and try a disposable synthetic string. In browser DevTools, check that typing generates no request and that the string is absent from browser storage. Keep the field masked in evidence.
- Complete Awareness Quiz. Confirm the score appears in History. Restart the application with `sudo systemctl restart trisentra` and confirm the earlier login event and quiz attempt remain visible.

Inspect service state and recent synthetic records on Ubuntu.

```bash
systemctl is-active nginx trisentra postgresql
sudo nginx -t
sudo -u postgres psql -X -d trisentra -c 'SELECT id, account_id, successful, occurred_at FROM login_events ORDER BY id DESC LIMIT 5;'
sudo -u postgres psql -X -d trisentra -c 'SELECT id, account_id, score, total, created_at FROM quiz_attempts ORDER BY id DESC LIMIT 5;'
sudo journalctl -u trisentra -n 40 --no-pager
```

## Hand off PostgreSQL for hybrid

Stage 1 uses PostgreSQL on loopback. With Malak and Doaa, agree on a private VM network and the source address PostgreSQL actually sees from the team cluster. A VirtualBox host-only adapter can supply a private VM address if the Minikube driver can route to it. Keep NAT for package downloads. Confirm private routing from the intended Pod before opening the database listener.

On Ubuntu use `pg_lsclusters` and PostgreSQL `SHOW config_file` / `SHOW hba_file` to locate the active cluster. Add the VM's private IP alongside localhost in `listen_addresses`. Install a lab TLS certificate with the VM hostname or IP in its subject alternative names and configure the cluster's TLS settings. Add a `hostssl trisentra trisentra_runtime APPROVED_SOURCE_CIDR scram-sha-256` rule and allow TCP 5432 only from that source on the private interface in the VM firewall. Restart the active cluster and check the effective configuration. Keep public and bridged forwarding off.

Share the private hostname/IP, PostgreSQL version, database and role names, source CIDR, CA certificate and application revision with Malak and Doaa. Transfer the runtime credential privately for a Kubernetes Secret and use `sslmode=verify-full` with the trusted CA. Confirm an authenticated `SELECT 1` from the team Pod. Then record existing synthetic event and quiz attempt IDs, replace one app Pod, and recheck the same IDs through PostgreSQL and the app. Record the actual network settings and evidence once the team test runs.

## Measurements and report evidence

| Measure | How to collect it | Observed result |
| --- | --- | --- |
| Service startup | With PostgreSQL and Nginx already running, time from `systemctl start trisentra` to the first successful HTTP response on `/login`. Record seconds and probe interval. | Pending |
| Disk usage | Record guest filesystem usage with `df -h /`, app and database directory sizes with `sudo du -sh /opt/trisentra /var/lib/postgresql`, and actual host VDI bytes separately. | Pending |
| Idle memory | With one app service, no active browser traffic and after a fixed 60-second idle period, record `free -m` and `systemctl show -p MemoryCurrent trisentra nginx`. Record PostgreSQL memory from the active cluster unit separately. | Pending |
| App stop | Stop only `trisentra`. Record the HTTP status and database status, then start the app and check the same event and quiz IDs. | Pending |
| Four copies | Coordinate the interpretation with Wedyan. For four app instances on this VM, time startup of four separate Gunicorn listeners with distinct loopback ports behind one Nginx upstream, all using the same database. Record operator steps, health checks and elapsed seconds. | Pending |

Save screenshots under `docs/evidence/vm/` showing the VM configuration, Windows browser URL, dashboard, quiz history, and matching database records. Record timestamp, app revision, test conditions, and any problems and fixes. Share measured results with Wedyan. For Doaa's video segment show the VirtualBox guest, the Nginx URL, and a persisted quiz result or login event. Explain where each service runs and where records survive an app restart.

AI assistance was used to draft the VM deployment files and verification guide. Runtime and team integration results should be added from the actual demonstrations.
