# TriSentra four-stage deployment comparison

CET322 Introduction to Cloud Computing
Local lab measurements from 2 December 2026

| Measure | Stage 1 · Ubuntu VM | Stage 2 · Docker | Stage 3 · Kubernetes | Stage 4 · Hybrid |
|---|---|---|---|---|
| App startup | 1.084 s to first sign-in response through Nginx | 1.951 s to first sign-in response after starting the existing app container | 5.952 s to scale from zero to two ready Pods and get a sign-in response through the Service | 6.305 s to scale from zero to two ready Pods and get a sign-in response through the Service |
| Disk usage | 37 MiB app installation and Python environment, 64 MiB PostgreSQL data, 13 GiB used on the VM root filesystem | 47.7 MiB app image, 159.6 MiB PostgreSQL image, 47 MiB database data | 50.1 MB app image, 167 MB PostgreSQL image, 47 MiB database data on a 1 GiB claim | 50.1 MB app image shared with Stage 3, 64 MiB PostgreSQL data directory shared with Stage 1 |
| Idle memory after 60 s | 73.9 MiB app, 3.6 MiB Nginx, 64.9 MiB PostgreSQL | 73.96 MiB app container, 21.22 MiB PostgreSQL container | 149 MiB across two app Pods, 36 MiB PostgreSQL Pod | 148 MiB across two app Pods, 35.9 MiB VM PostgreSQL service |
| App stop and recovery | Nginx returned HTTP 502. PostgreSQL stayed active. Quiz results remained visible after restart. | Port refused the connection and curl reported HTTP 000. PostgreSQL stayed healthy. The quiz record remained after app restart. | One app Pod was replaced in 5.897 s. Two Pods became ready again and both test records survived. | One app Pod was replaced in 6.159 s. Two Pods became ready again and the original login and quiz IDs remained. A later login wrote a new event. |
| Effort to run four copies | 1.421 s to start three temporary systemd units and probe all four Gunicorn listeners | 4.709 s to start three extra containers and probe all four listeners | 6.286 s to scale from two to four ready Pods. The Service listed four endpoints and the browser URL still worked. | 6.054 s to scale from two to four ready Pods. Four endpoints reported ready and the Service returned HTTP 200 afterward. |

## How to interpret the results

- The database was already running for each app startup measurement. Stage 1 and Stage 2 started one app service or container. Stage 3 and Stage 4 started two app Pods and waited for rollout and a Service response. The timings are individual observations.
- Disk figures describe different things across stages: an installed app directory, container images, and database data. MB and MiB are kept in the units reported. Stage 4's shared app image and VM database should be counted only once when reporting total lab storage.
- Memory tools and accounting differ. Stages 1 and 2 report one application service or container. Stages 3 and 4 report two app Pods. The VM PostgreSQL samples in Stages 1 and 4 were taken at different times from the same service.
- The single-instance tests stopped the only web app. The Kubernetes tests removed one of two app Pods. The tests checked recovery and persistence. They did not sample browser requests continuously during Pod replacement.
- The VM and Docker four-copy timings include direct listener probes. The Kubernetes timings end at rollout completion, with Service checks afterward. These are operational measurements. They do not compare throughput.

## Summary for the final report

All four models served the same TriSentra features and preserved synthetic records during their respective recovery checks. The VM and Docker tests used an explicit app restart, while Kubernetes automatically replaced a deleted app Pod. The Hybrid setup retained this recovery behavior while reading and writing to PostgreSQL on the Ubuntu VM over verified TLS 1.3. The experiment used a single VMware guest and did not test host failure, database failover, or sustained load.
