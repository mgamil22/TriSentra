# Stage 3 Kubernetes setup

This setup uses the Stage 2 app image and runs PostgreSQL in Minikube with a persistent volume. Run the commands from the repository root in Bash on Ubuntu. Install Minikube and Docker first. Use the [Stage 2 guide](../docker/README.md) to build the image and export it with `docker save`, or use the tested archive described in the [Stage 2 report](../../docs/evidence/docker/TriSentra_Stage_2_Report.pdf).

## Start the cluster and load the image

```bash
minikube start -p trisentra-stage3 --driver=docker --cpus=2 --memory=2300
minikube -p trisentra-stage3 image load "$HOME/Downloads/trisentra-app-stage2.tar"

minikube -p trisentra-stage3 kubectl -- create namespace trisentra
k3() {
  minikube -p trisentra-stage3 kubectl -- -n trisentra "$@"
}
```

## Configure PostgreSQL and the app

Generate private local settings once. Keep them for the lifetime of this test database.

```bash
(
  umask 077
  set -o noclobber
  printf 'POSTGRES_PASSWORD=%s\nTRISENTRA_RUNTIME_PASSWORD=%s\nSECRET_KEY=%s\nTRISENTRA_DEMO_PASSPHRASE=%s\n' \
    "$(openssl rand -hex 24)" "$(openssl rand -hex 24)" \
    "$(openssl rand -hex 32)" "$(openssl rand -hex 12)" > .env.stage3
)
```

Then apply the database and run the setup Job. The Job initializes the Login Monitor, seeds the quiz, and sets up a restricted database login.

```bash
sed -n '/^POSTGRES_PASSWORD=/p' .env.stage3 |
  k3 create secret generic postgres-auth --from-env-file=/dev/stdin

k3 apply -f deployments/kubernetes/postgres.yaml
k3 rollout status deployment/postgres --timeout=180s
k3 create secret generic trisentra-db-setup --from-env-file=.env.stage3
k3 apply -f deployments/kubernetes/db-setup.yaml
k3 wait --for=condition=complete job/trisentra-db-setup --timeout=120s
k3 logs job/trisentra-db-setup
```

Confirm the Job reports five quiz questions before starting the app.

```bash
(
  . ./.env.stage3
  printf 'DATABASE_URL=postgresql://trisentra_runtime:%s@postgres:5432/trisentra\nSECRET_KEY=%s\n' \
    "$TRISENTRA_RUNTIME_PASSWORD" "$SECRET_KEY"
) | k3 create secret generic trisentra-app-settings --from-env-file=/dev/stdin

k3 apply -f deployments/kubernetes/app.yaml
k3 rollout status deployment/trisentra-app --timeout=120s
k3 get pods,services,pvc
printf 'http://%s:30083/login-monitor/login\n' "$(minikube -p trisentra-stage3 ip)"
```

Open the printed URL in Ubuntu. Sign in as `demo-analyst` using the synthetic passphrase from `.env.stage3`. The local lab manifest uses HTTP with secure cookies disabled. Keep the environment file and Secret values private.

Verify both app Pods are ready, record a synthetic login and quiz result, then check those records after one app Pod is replaced. Scale to four replicas and confirm that the same Service address still works. Return to two replicas after the check. [Stage 3 report and measurements](../../docs/evidence/kubernetes/TriSentra_Stage_3_Report.pdf)
