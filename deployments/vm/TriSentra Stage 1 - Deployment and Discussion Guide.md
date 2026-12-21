# TriSentra — Stage 1 VM Deployment

**Hagar Abdelkader · CET322 · Stage 1 (assigned role)**

The final Stage 1 report credits Malak with running the deployment commands and browser checks on 2 December 2026. This guide documents the team deployment for review and discussion.

## 1. My responsibilities

1. Prepare the Ubuntu virtual machine and configure its resources and networking.
2. Deploy the integrated TriSentra application and PostgreSQL database.
3. Configure Nginx and Gunicorn and verify access from the Windows host.
4. Test the application, data persistence and recovery, and collect the five VM measurements.
5. Prepare the VM-hosted database for Hybrid integration and document the deployment.

## 2. Virtual machine: advantages and disadvantages

| Advantages | Disadvantages |
| --- | --- |
| Isolated environment with its own operating system | Higher resource consumption than containers in typical deployments |
| Control over CPU, RAM, storage and networking | Longer startup time |
| Flexible guest OS and software installation | More manual configuration for scaling |
| Snapshots and recovery options | Guest OS maintenance and updates |

A Type 2 hypervisor runs on an existing host operating system and manages virtual hardware. The project plan proposed VirtualBox; the final Stage 1 report documents VMware Workstation. The recorded VM ran Ubuntu 26.04.1 LTS with 2 vCPUs, 5,360 MiB memory and a 30 GiB virtual disk.

## 3. Architecture

### Stage 1 — Virtual Machine

![Stage 1 VM architecture](trisentra-vm-architecture.png)

Windows accesses Nginx on the Ubuntu VM at port **8080**. Nginx forwards HTTP requests to Gunicorn on **127.0.0.1:8000**. Flask processes requests, uses Psycopg to connect to PostgreSQL locally and renders HTML with Jinja2.

### Stage 4 — Hybrid

![Stage 4 hybrid architecture](trisentra-hybrid-architecture.png)

Kubernetes manages application Pods built from the Docker image. PostgreSQL stays on the Ubuntu VM. Each application Pod uses the configured database address and TCP port through Psycopg. Separating the database from the application allows committed records to survive application Pod replacement. The tested Hybrid deployment used Minikube, the Stage 2 image, a private bridge address of 192.168.49.1, and a database client source of 192.168.49.2. The separate trisentra_hybrid login inherits the runtime privileges. PostgreSQL uses TLS and SCRAM authentication, with sslmode=verify-full in the Kubernetes Secret.

## 4. Technologies

| Technology | Purpose |
| --- | --- |
| VMware Workstation / Ubuntu | Provide a separate guest operating system and virtual resources. |
| Nginx | Reverse proxy that receives and forwards HTTP requests. |
| Gunicorn | WSGI server that runs the Flask application. |
| Flask | Python web framework that handles routes and backend logic. |
| Jinja2 | Template engine that renders dynamic HTML with data from Flask. |
| HTML, CSS, JavaScript | User interface and client-side password checking. |
| PostgreSQL | Relational database that stores login events and quiz results. |
| Psycopg | Python database driver for PostgreSQL and SQL queries. |
| systemd | Manages services, boot startup, logs and recovery. |
| venv | Isolates Python application dependencies. |

## 5. Networking and ports

| Concept | Explanation |
| --- | --- |
| NAT | Gives the VM outbound access through the host. |
| Port Forwarding | Maps a host port to a guest port for incoming connections when needed. |
| Bridged Network | Connects the VM as a separate device on the physical network. |
| Host-Only Network | Creates a private network between the host and VM. |
| HTTP | Protocol used by the browser, Nginx and Gunicorn. |
| TCP / Unix socket | Stage 1 PostgreSQL uses a local Unix socket. Hybrid uses a network connection to the VM. |

| Endpoint | Purpose |
| --- | --- |
| 192.168.52.128:8080 | Observed Stage 1 VM address and Nginx port. Check the current IP before the demo. |
| 127.0.0.1:8000 | Internal Gunicorn listener in Ubuntu. |
| 5432/TCP | Default PostgreSQL network port used for remote access when configured. |
| 22/TCP | Standard SSH port for remote administration if SSH is enabled. |

The Stage 1 reference shows direct browser access to the VM IP. The tested Hybrid connection uses the private Minikube bridge and TLS. Verify the VM network adapter mode before describing any port-forwarding rule.

## 6. Deployment procedure

| Step | What I configured |
| --- | --- |
| 1. Environment | Ubuntu VM, IP address, application files and required packages. |
| 2. Database | Created the `trisentra` database and setup role, initialized Login Monitor and Quiz data. |
| 3. Python environment | Created a virtual environment and installed dependencies from `requirements.txt`. |
| 4. Web server | Started Gunicorn, configured Nginx and tested the application from Windows. |
| 5. Security and service | Created the restricted runtime role, configured local environment variables and enabled the systemd service. |
| 6. Verification | Checked the three modules, persistence after app restart, and the five comparison measurements. |

## 7. Commands to know

Run inspection and verification commands inside Ubuntu. Setup commands are for a fresh VM.

### VM, network and versions

Recorded software versions: PostgreSQL 18.6, Python 3.14, Flask 3.1.3 and Gunicorn 23.0.0.

| Command | Purpose |
| --- | --- |
| `lsb_release -ds` | Display the Ubuntu version. |
| `systemd-detect-virt` | Identify the detected virtualization environment. |
| `nproc` | Count virtual CPUs. |
| `free -m` | Display memory in MiB. |
| `lsblk -o NAME,SIZE,TYPE` | Show storage devices and partitions. |
| `hostname -I` | Display VM IP addresses. |
| `ip -brief address` | Show network interfaces and addresses. |
| `ip route` | Show routing and the default gateway. |
| `sudo ss -ltnp` | List listening TCP ports and their processes. |
| `nginx -v` / `psql --version` | Check Nginx and PostgreSQL client versions. |
| `/opt/trisentra/.venv/bin/gunicorn --version` | Check the installed Gunicorn version. |
| `/opt/trisentra/.venv/bin/python -m pip show Flask Jinja2 psycopg` | Check installed Python package versions. |

### Installation and database setup

| Command | Purpose |
| --- | --- |
| `sudo apt update` | Refresh package information. |
| `sudo apt install nginx postgresql python3-venv curl` | Install deployment dependencies. |
| `sudo -u postgres createdb trisentra` | Create the database. |
| `sudo -u postgres createuser malak` | Create the original setup role. |
| `python3 -m venv .venv` | Create a Python virtual environment. |
| `.venv/bin/python -m pip install -r requirements.txt` | Install application libraries. |
| `.venv/bin/python -m flask --app app init-login-monitor` | Initialize Login Monitor with the required environment and synthetic passphrase. |
| `psql -d trisentra -v ON_ERROR_STOP=1 -f database/awareness_quiz.sql -f database/awareness_quiz_seed.sql` | Create Quiz tables and seed questions. |
| `sudo -u trisentra_runtime psql -d trisentra -c 'SELECT current_user, count(*) FROM quiz_questions;'` | Verify the restricted runtime role can read questions. |

### Application and service management

| Command | Purpose |
| --- | --- |
| `.venv/bin/gunicorn --bind 127.0.0.1:8000 'app:create_app()'` | Start the manual Flask preview with the required environment variables. |
| `sudo nginx -t` | Validate Nginx configuration. |
| `sudo systemctl reload nginx` | Apply validated Nginx configuration. |
| `sudo systemctl daemon-reload` | Reload systemd unit definitions. |
| `sudo systemctl enable --now trisentra` | Start the application service and enable it at boot. |
| `systemctl is-active nginx trisentra postgresql@18-main.service` | Verify service status. |
| `sudo systemctl restart trisentra` | Restart the application service. |
| `sudo journalctl -u trisentra -n 25 --no-pager` | Display recent application logs. |
| `curl -I http://127.0.0.1:8080/login-monitor/login` | Test HTTP access through Nginx. |
| `sudo systemctl stop trisentra` / `sudo systemctl start trisentra` | Stop and restart the app during the recovery test. |

### PostgreSQL verification

| Command | Purpose |
| --- | --- |
| `sudo -u postgres psql -d trisentra` | Open the database console. |
| `\dt` | List database tables inside psql. |
| `SELECT id, successful, occurred_at FROM login_events ORDER BY id DESC LIMIT 5;` | Display recent login records. |
| `SELECT id, score, total FROM quiz_attempts ORDER BY id DESC LIMIT 5;` | Display saved quiz results. |
| `\q` | Exit PostgreSQL. |

## 8. Key configurations to explain

| Configuration | Meaning |
| --- | --- |
| `listen 8080;` | Nginx receives HTTP requests on port 8080. |
| `proxy_pass http://127.0.0.1:8000;` | Nginx forwards requests to Gunicorn. |
| `DATABASE_URL=postgresql:///trisentra` | Connect to local PostgreSQL through a Unix socket. |
| `SECRET_KEY` | Private key used by Flask to sign sessions. |
| `TRISENTRA_SECURE_COOKIES=0` | Supports the controlled HTTP lab preview. |
| `User=trisentra_runtime` | Runs the service with restricted privileges. |
| `--workers 2` | Runs two Gunicorn workers. |
| `Restart=on-failure` | Restarts the application if its process fails. |

## 9. VM measurements (recorded results)

| Measurement | Observed result | Method / command |
| --- | --- | --- |
| Startup time | 1.084 s | Time from starting `trisentra` to the first successful HTTP response. |
| Disk usage | App 37 MiB; DB 64 MiB; root filesystem 13 GiB used | `df -h /` and `sudo du -sh /opt/trisentra /var/lib/postgresql` |
| Idle memory | App 73.9 MiB; Nginx 3.6 MiB; PostgreSQL 64.9 MiB | After 60 seconds without activity, run `free -m` and `systemctl show -p MemoryCurrent trisentra nginx postgresql@18-main.service`. |
| App stop and recovery | HTTP 502 while stopped; PostgreSQL active; quiz attempts preserved | Stop the app, check the HTTP response and database state, then start it and verify saved records. |
| Four copies | 1.421 s | Run temporary Gunicorn services on ports 8001–8003 alongside the baseline on 8000. Test all four directly. |

See the [Stage 1 report and screenshots](../../docs/evidence/vm/) for actual measurements and evidence.

## 10. Live demonstration

1. Show the VM details, IP address and technology versions.
2. Show that Nginx, Gunicorn's systemd service and PostgreSQL are running.
3. Open TriSentra from Windows using the VM IP and port 8080.
4. Demonstrate Login Monitor, Password Checker and Quiz History.
5. Show saved records in PostgreSQL.
6. Explain how the shared database supports the Hybrid architecture.

The original Stage 1 command reference contains the complete installation scripts, database grants, measurement commands and recovery steps.
