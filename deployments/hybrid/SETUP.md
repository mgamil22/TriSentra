# Hybrid deployment setup

The tested setup reuses the Stage 3 Minikube profile and the Stage 2 image. The Hybrid application runs in its own namespace and reads and writes the existing Stage 1 Ubuntu PostgreSQL database. See the [Stage 4 report](../../docs/evidence/hybrid/TriSentra_Stage_4_Report.pdf) for the observed results.

## Prepare the database on Ubuntu

1. Verify the Stage 1 database is online with the integrated schema and the restricted `trisentra_runtime` role. Verify that Minikube has the local `trisentra-app:stage2` image.
2. Confirm the private bridge address and the source PostgreSQL will see. In this run the VM bridge was `192.168.49.1` and the connection reached the VM from `192.168.49.2`. Recheck on another host before applying the configuration.
3. Create a separate `trisentra_hybrid` login with a generated SCRAM password and grant it `trisentra_runtime`. Use a hexadecimal password or URL-encode it before building the DSN. Store the password and a generated signing key of at least 32 characters in a private local `.env.stage4` with keys `HYBRID_DB_PASSWORD` and `SECRET_KEY`.
4. Issue a lab server certificate with the private bridge IP in the certificate's subject alternative name. Install the server certificate and key for PostgreSQL. The private key belongs on the VM with access restricted to the PostgreSQL service account. Keep the CA private key local. Use only the public CA certificate in Kubernetes.
5. Configure PostgreSQL to listen on localhost and the private bridge IP, enable TLS, and point it to the installed certificate and key. For the observed addresses, the access rule was `hostssl trisentra trisentra_hybrid 192.168.49.2/32 scram-sha-256`. Restrict database traffic to the observed private source and keep port 5432 off public interfaces. Check PostgreSQL's configuration and restart its service to apply the listener settings. Confirm the Stage 1 database still works.

## Deploy to Minikube

Run from the repository root in Bash. Set `HYBRID_VM_IP` to the verified bridge IP and `HYBRID_CA_CERT` to the path of the public CA certificate. Use the local profile name and a dedicated namespace. The two checked-in manifests reference Kubernetes configuration by name.

```bash
kh() {
  minikube -p trisentra-stage3 kubectl -- -n trisentra-hybrid "$@"
}

minikube -p trisentra-stage3 kubectl -- create namespace trisentra-hybrid
kh create configmap hybrid-db-ca --from-file=ca.crt="$HYBRID_CA_CERT"
(
  . ./.env.stage4
  printf 'DATABASE_URL=postgresql://trisentra_hybrid:%s@%s:5432/trisentra?sslmode=verify-full&sslrootcert=/etc/trisentra/db-ca/ca.crt\nSECRET_KEY=%s\n' \
    "$HYBRID_DB_PASSWORD" "$HYBRID_VM_IP" "$SECRET_KEY"
) | kh create secret generic trisentra-hybrid-settings --from-env-file=/dev/stdin

kh apply -f deployments/hybrid/db-check.yaml
kh wait --for=condition=complete job/hybrid-db-check --timeout=90s
kh logs job/hybrid-db-check

kh apply -f deployments/hybrid/app.yaml
kh rollout status deployment/trisentra-hybrid --timeout=120s
kh get deployment,services
printf 'http://%s:30084/login-monitor/login\n' "$(minikube -p trisentra-stage3 ip)"
```

The check Job must report the Hybrid database role and `TLS: True` before proceeding. Open the printed URL in the Ubuntu browser and use a synthetic Stage 1 demo account. The app manifest uses HTTP for the local lab browser. Enable HTTPS and secure cookies if exposing the browser entry point beyond the lab.

Verify two ready app Pods, normal sign-in and quiz writes, persistence after app Pod replacement, and scaling from two to four. See the [Stage 4 plan](README.md) for the checklists and the [raw evidence](../../docs/evidence/hybrid/) for the completed lab run.
