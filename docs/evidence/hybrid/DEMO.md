# TriSentra Hybrid Demo and References

## Project overview

TriSentra is a cybersecurity training web application with a Login Monitor, Password Checker, and Awareness Quiz. The project compares four ways to run the same Flask application on one Ubuntu VM in VMware.

| Deployment | Application | PostgreSQL | Demo port |
|---|---|---|---|
| Ubuntu VM | Gunicorn and Flask behind Nginx | Ubuntu service | 8080 |
| Docker Compose | App container | Separate database container with a named volume | 8081 |
| Kubernetes | App Pods in Minikube | PostgreSQL Pod with a persistent volume claim | 30083 |
| Hybrid | App Pods in Minikube | The same Ubuntu PostgreSQL instance used by the VM deployment | 30084 |

## Hybrid demo video

Upload the MP4 to a GitHub Release named **TriSentra Final Demo** and link to the release from the repository README. Place this document at `docs/evidence/hybrid/DEMO.md` if including it in the repository. Before submission, check that the instructor can open the repository and video.

The recording follows a login event from the Hybrid website to PostgreSQL on Ubuntu:

1. Show the Hybrid website on port 30084, two ready app Pods, and the NodePort Service.
2. List the tables and show the login count and latest event before making a new sign-in.
3. Sign in once through Hybrid and show the new PostgreSQL record. Use the ID and timestamp from the recording.
4. Show that PostgreSQL sees the connection from Minikube at `192.168.49.2` and receives it at the Ubuntu bridge address `192.168.49.1`.
5. Delete one app Pod and show its replacement becoming ready. Query the same login ID to verify that it survived.
6. Show the Deployment scale from two ready replicas to four and back to two. Open the website again using the same Service address.

The Hybrid persistence check covers replacement of an application Pod. The database remains on the Ubuntu VM throughout the test. The separate Kubernetes deployment uses a PVC for its in-cluster PostgreSQL instance.

## AI assistance

I used ChatGPT to help understand deployment concepts, prepare and troubleshoot commands, and draft the demo captions and documentation. I ran the commands in my Ubuntu lab and recorded the Hybrid demo using output from that environment.

## Project references

- [Repository and setup index](https://github.com/mgamil22/TriSentra)
- [Ubuntu VM setup commands](https://github.com/mgamil22/TriSentra/blob/main/deployments/vm/TriSentra%20Stage%201%20Commands.txt)
- [Docker Compose setup](https://github.com/mgamil22/TriSentra/blob/main/deployments/docker/README.md)
- [Kubernetes setup and manifests](https://github.com/mgamil22/TriSentra/tree/main/deployments/kubernetes)
- [Hybrid setup and PostgreSQL connection configuration](https://github.com/mgamil22/TriSentra/blob/main/deployments/hybrid/SETUP.md)
- [Hybrid evidence and report](https://github.com/mgamil22/TriSentra/tree/main/docs/evidence/hybrid)
- [Login Monitor database schema](https://github.com/mgamil22/TriSentra/blob/main/database/login_monitor.sql)
- [Four-stage measurements and interpretation](https://github.com/mgamil22/TriSentra/blob/main/docs/measurements/README.md)
- [Final technical report](https://github.com/mgamil22/TriSentra/blob/main/docs/TriSentra_Final_Technical_Report.pdf)
