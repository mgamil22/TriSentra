# Stage 4 Hybrid Deployment Plan

**Lead:** Malak

**Review:** Confirm the design and network path with the teaching assistant in Week 11. Stage 4 is due in Week 12.

**Status:** Implemented and verified in the local VMware lab on 2 December 2026.

See the [setup guide](SETUP.md) and [Stage 4 report](../../docs/evidence/hybrid/TriSentra_Stage_4_Report.pdf). The sections below preserve the original plan and measurement template.

## 1. Architecture

Reuse the application image from Stage 2 and the Kubernetes Deployment and Service pattern from Stage 3. Run the application in Minikube and keep PostgreSQL on the existing Ubuntu VM. The database outlives individual application Pods, which makes the effect of Pod replacement visible during the demo.

```mermaid
flowchart LR
    Browser["Demo browser"] --> Access["Team-approved HTTPS entry point"]
    subgraph Cluster["Minikube Kubernetes cluster"]
        Service["TriSentra Service"]
        Pods["Flask application Pods<br/>2 initially, then 4"]
        Service --> Pods
    end
    subgraph VM["Hagar's Ubuntu VM"]
        DB["PostgreSQL"]
        Disk["Persistent VM disk"]
        DB --- Disk
    end
    Access --> Service
    Pods -->|"Private database connection"| DB
```

## 2. Component responsibilities

| Component | Responsibility |
|---|---|
| Demo browser and HTTPS entry point | Open the Login Monitor through a stable URL, submit normal synthetic sign-ins, and display the dashboard and history. |
| Kubernetes Service | Route browser requests to ready TriSentra application Pods. Keep the browser entry point stable as Pods change. |
| Kubernetes Deployment | Maintain the requested replica count, replace a deleted application Pod, and support scaling from two to four. |
| Flask application Pods | Verify demo account credentials, enforce dashboard permissions, record outcomes, and query statistics and alerts. Use the same image and shared configuration across replicas. |
| PostgreSQL on Ubuntu VM | Store synthetic demo accounts, login events, and alerts. Serve the common dataset to all replicas. |
| Persistent VM disk | Hold the PostgreSQL data directory independently of the Kubernetes Pod lifecycle. |

## 3. Team dependencies

| Owner | Needed before integration |
|---|---|
| Hagar | Provide the Ubuntu VM and PostgreSQL version, reachable private hostname or address, port, database name, approved connection method, and setup and runtime access. Confirm where the data directory resides and coordinate VM firewall and PostgreSQL client access. Share credentials through the agreed secret channel. |
| Wedyan | Supply the tested Docker application image, exact tag and digest or other immutable image reference, application commit, container port, WSGI startup command, and a way for Minikube to load or pull the image. Provide the comparison measurement method and receive the measured hybrid results. |
| Doaa | Provide the Minikube profile, namespace, Deployment and Service definitions, browser access method, replica controls, and Stage 3 readiness approach. Work with Malak on reachability, Pod replacement, scaling, and the backup video. |
| Malak | Agree the design with the teaching assistant, coordinate the database setup and shared configuration, run the Stage 4 checks, and collect evidence and the five measurements. |
| Omnia | Confirm the integrated app revision and any shared schema changes before database setup. Add a quiz persistence check only if the integrated quiz is available at demo time. |

## 4. Kubernetes and PostgreSQL integration

- **Image and Service.** Begin with two replicas using Wedyan's image. Confirm that the Service selector matches the Pod labels and that its target port matches the WSGI listener. Use Doaa's approved browser access method. Keep the PostgreSQL listener private.
- **VM reachability.** From a team-owned test Pod, verify private name resolution or addressing, TCP connectivity to the PostgreSQL port, and an authenticated query using the intended runtime role. Use the VM address reachable from the Minikube network. Confirm the observed client source address with Hagar before limiting VM firewall and PostgreSQL client rules to the required network. Agree on database transport protection for that path.
- **Schema setup.** Use PostgreSQL 14 or newer. Coordinate the shared schema with Omnia and run `flask --app app init-login-monitor` once using the setup role before starting the application replicas. The image must include [the module schema](../../database/login_monitor.sql) beside the application directory so the CLI can load it. Supply a synthetic `TRISENTRA_DEMO_PASSPHRASE` for setup only. Use `--sample-events` only when an empty synthetic event table should receive the optional fixtures.
- **Runtime database access.** Give the Pods a restricted database role. Verify SELECT on `demo_accounts`, `login_events`, and `login_alerts`, INSERT on events and alerts, any required event identity sequence access, and UPDATE on at least one account column for the sign-in row lock. Test a normal demo sign-in with this role as well as a read.
- **Configuration.** Inject `DATABASE_URL` and the same `SECRET_KEY` of at least 32 characters into every replica through a Kubernetes Secret. Keep the key stable across the replacement exercise so existing signed sessions can still be verified. Use the same `TRISENTRA_TIME_ZONE` across replicas. Keep Secure cookies enabled for the HTTPS browser URL. Capture environment variable names only in evidence.
- **Readiness and error checks.** Confirm the proposed readiness check matches the WSGI listener. The current Flask app has no dedicated health endpoint. A listener-level check alone cannot establish database readiness, so separately prove that a signed-in dashboard request can read records and that a demo sign-in can write one. If connectivity fails, check Service routing, VM reachability, PostgreSQL access rules, runtime grants, and application configuration before beginning the demo.

## 5. Data persistence checklist

- [ ] With two ready application Pods, open the dashboard through the Service using `demo-analyst`.
- [ ] Record an identifiable synthetic event with a normal demo sign-in. Note its event ID from a read-only PostgreSQL query and record the alias, outcome, and timestamp shown in history. If a synthetic alert fixture is available, also record its trigger event ID.
- [ ] Capture the pre-deletion dashboard and the matching PostgreSQL metadata. Record the selected dashboard time range so the same window can be checked afterward.
- [ ] With Doaa and the teaching assistant, select and delete one team-owned TriSentra application Pod. Leave the VM and PostgreSQL running.
- [ ] After the replacement is ready, refresh the same browser URL and use a fresh PostgreSQL connection to confirm the original event ID and metadata still exist. Compare the alert trigger ID as well if it was captured.
- [ ] Perform another normal demo sign-in after replacement. Verify that a new event appears and the original remains. Record the old and new IDs and any discrepancies. If the quiz is integrated, optionally repeat the persistence check with a synthetic quiz result.

## 6. Scaling and self-healing checklist

- [ ] Save the starting Deployment status, Service backends, Pod names and UIDs, and readiness state with two replicas. Keep the browser URL constant.
- [ ] Time one selected Pod deletion from the request to the replacement reaching Ready. Record the removed and replacement Pod names and UIDs, the number of ready replicas during the operation, and any observed browser errors or interruptions. Confirm desired and ready counts return to two and the Service includes the replacement.
- [ ] With Doaa, change the desired replica count from two to four. Record the elapsed time from the scale request until four Pods are Ready.
- [ ] Confirm four ready Service backends and check that the dashboard opens and a controlled synthetic sign-in still writes to the same VM database. Record any pending replicas, database errors, or resource limits.
- [ ] Return the replica count to the agreed lab baseline after the test and record the final state.

## 7. Performance measurement template

Use the same application revision, synthetic fixture, host conditions, and measurement definitions used for the other stages. Record the VM and Minikube CPU and memory allocations, replica count, image cache state, tool and sampling interval, and whether PostgreSQL was already running. Report the app, database, and platform overhead separately where the tools permit it. Document the accounting boundary to avoid counting shared VM or image layers twice.

| Required measure | Method | Observed result |
|---|---|---|
| Service startup time | Time from starting the application Deployment to two ready Pods and the first successful authorized browser dashboard load. Record the database and image cache state. Report seconds. | Pending |
| Disk space used | Measure app image and database storage, and record any VM or Minikube overhead separately. State whether disk figures are used or allocated space. Report MiB or GiB. | Pending |
| Idle memory usage | Sample at a fixed idle interval with two ready replicas and no active browser traffic. Record app Pod and database memory separately, with platform overhead if measured. Report MiB. | Pending |
| Behavior when application stops | Delete one app Pod. Record replacement time in seconds, observed browser errors or interruptions, and whether the identified event remains available. | Pending |
| Effort to run four copies | Record the operator actions, any configuration changes or blockers, and elapsed seconds from the scale request to four Ready. | Pending |

Send Wedyan the raw observations, units, measurement boundaries, and any limitations. If a measurement cannot be completed, record the reason and leave the result pending.

## 8. Screenshots and demonstration evidence

| Evidence to capture | What it should show |
|---|---|
| Architecture diagram | Browser entry point, Service and application Pods in Minikube, and PostgreSQL with persistent storage on the Ubuntu VM. |
| Hybrid configuration and baseline | Image reference, two ready replicas, Service backends, and evidence of a successful PostgreSQL query from the approved Pod network. |
| Before deletion | Browser history showing the selected synthetic event and read-only PostgreSQL output identifying the same record. |
| Pod replacement | Status before and after deletion with old and replacement Pod names or UIDs, timestamps, and the restored Ready count. |
| After deletion | The same original event in history and PostgreSQL, plus a new event written after replacement. |
| Scaling | Four Ready replicas and four ready Service backends, plus a working dashboard after scale-up. |
| Measurements and video | Raw timing and resource observations, a completed measurement table, and the Stage 4 clip for Doaa's approximately three-minute four-stage backup video. |

Use the team evidence location under `docs/evidence/`. Caption each capture with the step, timestamp, and expected behavior. Keep secret values, passphrases, session cookies, and personal data out of captures. In the live demo, show the hybrid diagram and dashboard, scale the deployment, and let the teaching assistant select an application Pod for deletion. Refresh the history and point out the retained record using the pre-deletion evidence.

## 9. Expected results and limitations

- **Expected:** The browser reaches Flask via the Service, and each ready replica uses the same VM-hosted PostgreSQL database. A completed synthetic sign-in writes an event. The original event remains after Pod replacement, and a subsequent sign-in can write a new record. Kubernetes returns to two ready replicas after a deletion and reaches four after scaling if lab resources permit.
- **Availability scope:** The exercise covers replacement of one application Pod. It does not establish zero downtime, recovery from VM or database failure, or database high availability. PostgreSQL and the Minikube host remain single failure points. Four replicas do not by themselves demonstrate higher throughput.
- **Measurement scope:** VM-to-cluster networking, shared host resources, image caches, and whether the database is already running affect comparisons. If routing or resources prevent the planned exercise, record the constraint and consult the teaching assistant about lab hardware before considering the fallback in the project plan.

[Project plan](../../PROJECT_PLAN.md) · [Login Monitor implementation and local test results](../../docs/login_monitor/README.md) · [Stage 1 VM](../vm/README.md) · [Stage 2 Docker](../docker/README.md) · [Stage 3 Kubernetes](../kubernetes/README.md)
