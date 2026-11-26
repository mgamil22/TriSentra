# TriSentra — Cloud-Based Cybersecurity & Awareness Platform

**Slogan:** Monitor. Protect. Educate.  
**Course:** CET322 Introduction to Cloud Computing | Track D: Cybersecurity  
**Team:** Malak, Omnia, Hagar, Wedyan, Doaa

## 1. Purpose and scope

Build one functional educational web application with three integrated modules and one shared PostgreSQL database. The purpose is to demonstrate and compare four cloud deployment models, not to build an offensive security tool or protect external websites. Use synthetic accounts and records exclusively.

Target users: students, security-awareness learners and IT administrators.

### Modules
- **Login Monitor (Malak):** Login interface for synthetic accounts; successful/failed login event history, timestamps, summary counts and alerts for repeated failures within TriSentra. Never record passwords. Dashboard is restricted to authorized demo users.
- **Password Strength Checker (Omnia):** Evaluate example passwords locally in the browser; display understandable strength feedback and advice on long, unique passwords. Never transmit, log or store checker inputs. Tell users not to enter real passwords.
- **Security Awareness Quiz (Omnia):** Multiple-choice questions on recognizing phishing, account safety, privacy and safe online behavior. Calculate scores, explain answers and save synthetic quiz results.

### Architecture and stack
- One Flask web application with HTML/CSS/JavaScript.
- One PostgreSQL database containing synthetic account identifiers, protected authentication records, login-event metadata, quiz questions and quiz results.
- Browser → web application → PostgreSQL. Password checking occurs locally.
- Use maintained frameworks and secure defaults. Keep secrets and real personal data out of the repository.
- Keep the application small and portable, with configurable database connections and repeatable deployment documentation.

## 2. Team responsibilities

### Malak — Team Lead, Module 1 and Hybrid Engineer
- Prepare the one-page proposal, project objectives, users, architecture sketch and role assignments.
- Organize private shared repository, milestones and team communication.
- Coordinate interfaces, shared schema and application navigation with Omnia.
- Develop login page, monitoring dashboard, synthetic login event tracking, summary statistics and alerts for repeated failed events.
- Validate legitimate demo sign-ins and controlled synthetic event records; verify accurate history and alerts; capture evidence.
- Lead Stage 4 by integrating Hagar's database VM, Wedyan's application image and Doaa's Kubernetes deployment.
- Confirm database reads/writes, persistence after a team-owned application Pod is deleted, and scaling with Doaa.
- Collect the five hybrid measurements and send them to Wedyan.
- Document hybrid architecture, rationale, setup, screenshots and results; compile report and contribution statement.

### Omnia — Modules 2 and 3, Shared Database
- Set up shared Flask application structure, navigation, dependencies and configuration template.
- Design PostgreSQL schema and synthetic seed data in collaboration with Malak.
- Implement local password checker, strength feedback and recommendations; verify no checker input reaches the server or database.
- Prepare quiz questions, options, correct answers and explanations.
- Implement quiz submission, scoring, answer feedback, result storage and history.
- Integrate all three modules with Malak; validate normal functionality and database reads/writes.
- Deliver an early working application, schema, dependencies and run instructions to deployment engineers.
- Write application/database report section and tests; provide screenshots.

### Hagar — VM Engineer (Stage 1)
- Prepare Ubuntu Server in VirtualBox; record VM resources and configuration.
- Install application dependencies, Nginx and PostgreSQL; deploy application and verify host-browser access.
- Verify application functionality and persistent records.
- Document repeatable installation/startup steps and take screenshots.
- Prepare VM-hosted database for hybrid deployment, coordinating with Malak and Doaa.
- Collect VM measurements; send findings to Wedyan.
- Write Stage 1 report section and supply VM demo footage.

### Wedyan — Docker Engineer (Stage 2) and Comparison Analyst
- Build application image with Dockerfile.
- Run application and database as separate containers on one network; use persistent database volume.
- Validate normal application operation and data persistence after container restart.
- Document image, network, volume, startup and evidence; supply image to Doaa and Malak.
- Collect Docker measurements and gather the other three models' results.
- Complete four-model comparison using observed values, units, consistent conditions and honest limitations.
- Write Docker and comparison report sections; supply demo footage.

### Doaa — Kubernetes Engineer (Stage 3) and Demonstration Coordinator
- Prepare local Minikube and kubectl environment.
- Use Wedyan's application image; create Deployment and Service YAML with two application replicas.
- Verify normal browser access and application functionality.
- Demonstrate replica replacement after deletion of an application Pod and scale from two replicas to four.
- Support hybrid connectivity and persistence verification with Malak and Hagar.
- Collect Kubernetes measurements; send them to Wedyan.
- Write Stage 3 report section; assemble approximately three-minute backup video from all four demos; coordinate rehearsal.

## 3. Four mandatory deployment models

| Stage | Owner | Due | Acceptance |
|---|---|---|---|
| 1 – Virtual machine | Hagar | Week 10 | Ubuntu VM, Nginx-accessible application, database, repeatable instructions |
| 2 – Containers | Wedyan | Week 10 | Dockerfile/image, two communicating containers, network, volume, data survives restart |
| 3 – Kubernetes | Doaa | Week 11 | Minikube, Deployment with two replicas, Service, Pod replacement, scaling to four, saved YAML |
| 4 – Hybrid | Malak + team | Week 12 | Same image and Kubernetes application connected to PostgreSQL on existing VM; records survive Pod deletion; architecture diagram |

Hybrid: Browser → Kubernetes Service → application Pods → PostgreSQL on Ubuntu VM. Agree hybrid design with teaching assistant in Week 11 and confirm connectivity. If hardware is insufficient, request a lab machine before considering the reduced-mark fallback.

## 4. Milestones
- Week 9: confirm topic, proposal, roles, architecture and GitHub repository; agree module integration contract.
- Week 10: working application; VM and Docker stages in parallel; checkpoint 1.
- Week 11: Kubernetes stage; checkpoint 2; agree hybrid design.
- Week 12: hybrid stage; checkpoint 3; gather actual measurements.
- Week 13: repository, report, video, contribution statement and demonstration.
- Week 14: remaining demonstrations.

## 5. Required deliverables
| ID | Deliverable | Due |
|---|---|---|
| D1 | One-page proposal with team, roles, problem, users, components and architecture sketch | End of week 9 |
| D2 | Three live checkpoints, approximately 5 minutes each | Weeks 10–12 |
| D3 | Git repository with source, VM setup, Dockerfile, Kubernetes YAML and runnable README | Week 13 |
| D4 | Technical report, maximum 8 pages | Week 13 |
| D5 | Live presentation (10 minutes) and Q&A (5 minutes) | Weeks 13–14 |
| D6 | Approximately 3-minute backup video showing all four deployments | Before demo |
| D7 | Individual contribution table and confidential individual peer evaluations | Week 13 |

## 6. Measurement template
Use the same app version and comparable conditions. Do not invent results.

| Measure | VM | Docker | Kubernetes | Hybrid |
|---|---|---|---|---|
| Service startup time | TBD | TBD | TBD | TBD |
| Disk space used | TBD | TBD | TBD | TBD |
| Idle memory usage | TBD | TBD | TBD | TBD |
| Behavior when application stops | TBD | TBD | TBD | TBD |
| Effort to run four copies | TBD | TBD | TBD | TBD |

## 7. Repository plan (proposed)
- PROJECT_PLAN.md: this document
- README.md: setup and run instructions
- app/: shared application and module code
- database/: schema and synthetic seed data
- deployments/vm/: VM instructions
- deployments/docker/: Docker configuration
- deployments/kubernetes/: Kubernetes configuration
- deployments/hybrid/: hybrid documentation/configuration
- docs/: architecture, measurements, report drafts and evidence

## 8. Working instructions for Codex
- Read this plan and inspect the existing repository before editing.
- Start with repository organization and shared application design. Do not assume any implementation is already complete.
- Work step by step; explain each change in beginner-friendly English and wait for confirmation before advancing to the next major milestone.
- Preserve teammates' work and coordinate changes involving shared files. Never overwrite work without review.
- Use synthetic data and team-owned educational environments only; no external scanning, attacks, exploit development, real credential collection or offensive automation.
- Never commit credentials, keys, real passwords or personal information.
- Produce simple, maintainable functionality and tests for normal operation. Record real evidence and do not fabricate measurements.
- Keep the scope aligned with CET322. Extra application features are not required for marks.
- Document AI assistance, sources and limitations. Every team member must understand the submitted work.

## 9. Grading and final demonstration
Proposal 1; VM 2; Docker 3; Kubernetes 4; hybrid 3; final demonstration 3; report/repository 3; teamwork 1. Total: 20 marks.

Demo: 1 minute problem/users; 2 minutes architecture; 4 minutes live hybrid system and scaling; 1 minute TA-selected application Pod deletion and retained records; 2 minutes measured comparison and conclusion. Every member presents or answers questions.

Status: project plan agreed; implementation and measurements not yet completed.
