# TriSentra deployment architecture

The four stages show different ways to run the same application. Stage 4 uses PostgreSQL from the Ubuntu VM in Stage 1.

```mermaid
flowchart TB
    U["Browser · TriSentra"]
    subgraph VM["Stage 1 · Ubuntu VM"]
      V1["Nginx · port 8080"] --> V2["Gunicorn + Flask · port 8000"]
      V2 -->|Local socket| VDB["PostgreSQL 18 · VM disk"]
    end
    subgraph Docker["Stage 2 · Docker Compose"]
      D1["App container · host port 8081"] -->|Compose network| DDB["PostgreSQL 17 container"]
      DDB --> DV["Named volume · pgdata"]
    end
    subgraph K8s["Stage 3 · Minikube"]
      KS["NodePort Service · 30083"] --> KP["Flask app Pods · 2 replicas, scale to 4"]
      KD["App Deployment"] -->|Manages replicas| KP
      KSEC["App settings Secret"] -.->|Database URL and signing key| KP
      KP --> KDS["PostgreSQL Service · 5432"]
      KDS --> KDB["PostgreSQL 17 Pod"]
      KDB --> PVC["Persistent volume claim · 1 GiB"]
    end
    subgraph Hybrid["Stage 4 · Hybrid namespace in Minikube"]
      HS["NodePort Service · 30084"] --> HP["Flask app Pods · 2 replicas, scale to 4"]
      HD["Hybrid Deployment"] -->|Manages replicas| HP
      HSEC["App settings Secret"] -.->|Database URL and signing key| HP
      CA["Public CA certificate · ConfigMap"] -.->|Mounts certificate| HP
    end
    U --> V1
    U --> D1
    U --> KS
    U --> HS
    HP -->|Verified TLS · private bridge| VDB
```
