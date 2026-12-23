# TriSentra

TriSentra is a CET322 educational Flask and PostgreSQL project. The Login Monitor uses synthetic accounts and controlled events.

![TriSentra Login Monitor dashboard in Midnight Gold dark mode](docs/login_monitor/screenshots/dashboard-dark.png)

- [Login Monitor setup, test results, and integration handoff](docs/login_monitor/README.md)
- [Team scope and deployment milestones](PROJECT_PLAN.md)
- [Integrated application quickstart and Omnia handoff](docs/omnia/README.md)

## Deployment guides and reports

[View the four-stage deployment architecture diagram](docs/deployment-architecture.md).

| Stage | Setup | Test report | Evidence |
|---|---|---|---|
| 1. Ubuntu VM | [VMware setup commands](deployments/vm/TriSentra%20Stage%201%20Commands.txt) | [Stage 1 report](docs/evidence/vm/TriSentra_Stage_1_Report.pdf) | [VM screenshots](docs/evidence/vm/) |
| 2. Docker | [Docker setup guide](deployments/docker/README.md) | [Stage 2 report](docs/evidence/docker/TriSentra_Stage_2_Report.pdf) | [Docker screenshots](docs/evidence/docker/) |
| 3. Kubernetes | [Minikube setup guide](deployments/kubernetes/README.md) | [Stage 3 report](docs/evidence/kubernetes/TriSentra_Stage_3_Report.pdf) | [Kubernetes screenshots](docs/evidence/kubernetes/) |
| 4. Hybrid | [Hybrid setup guide](deployments/hybrid/SETUP.md) | [Stage 4 report](docs/evidence/hybrid/TriSentra_Stage_4_Report.pdf) | [Hybrid screenshots and TLS evidence](docs/evidence/hybrid/) |

- [Four-stage measurement comparison](docs/measurements/README.md)
- [Final technical report](docs/TriSentra_Final_Technical_Report.pdf)
