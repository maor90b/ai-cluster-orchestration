# 🚀 AI Cluster Orchestrator

A distributed system simulation for managing High-Performance Computing (HPC) nodes. This project simulates an **AMD Instinct MI300X** GPU cluster with real-time monitoring, RDMA fabric health checks, and dynamic node discovery.

![Project Status](https://img.shields.io/badge/Status-Active-success)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Ready-326CE5?logo=kubernetes&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker&logoColor=white)

---

## 📸 Dashboard Preview

![AI Cluster Dashboard](assets/dashboard-screenshot.png)

*Real-time monitoring of GPU cluster with temperature, VRAM usage, RDMA fabric status, and node health visualization.*

---

## ⚠️ SYSTEM REQUIREMENT

**! IMPORTANT !**

This project is designed for **LINUX environments only**.

- **Windows Users:** You MUST use WSL2 (Ubuntu) or the provided Dev Container.
- **Native Windows (PowerShell/CMD)** is NOT supported due to signal handling.

---

## 🏗️ Architecture

The system consists of four decoupled components:

1. **Orchestrator (Backend):** A **FastAPI** server that acts as the "Brain". It receives heartbeats from nodes and exposes APIs for the dashboard.
2. **Dashboard (Frontend):** A **React** UI that visualizes the cluster state in real-time. It polls the orchestrator for updates.
3. **GPU Agents (Workers):** Python scripts that simulate physical GPU nodes. They generate synthetic telemetry (Temperature, VRAM, RDMA Fabric Status) and report to the Orchestrator.
4. **Redis:** The ephemeral "State Store" used for service discovery and node registry.

```mermaid
graph LR
    A[GPU Agent 1] -->|Heartbeat JSON| B(FastAPI Backend)
    C[GPU Agent 2] -->|Heartbeat JSON| B
    B <-->|Read/Write| D[(Redis Database)]
    E[React Dashboard] -->|Poll /api/nodes| B
```

---

## ⚡ Quick Start

You have two modes of operation depending on your goal.

### OPTION A: Developer Mode (Local)

**Best for:** Coding, debugging, and rapid changes.

#### 1. First Time Setup
Install all Python and Node.js dependencies:
```bash
task setup
```

#### 2. Launch Everything
Run the "Mission Control" script. This starts Redis, the Backend, and the Frontend:
```bash
./launch.sh
```

* **Dashboard:** [http://localhost:3000](http://localhost:3000)
* **API Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)

#### 3. Simulate Scale
To simulate a larger cluster, open a **new terminal** and spawn more agents manually:
```bash
task start-agent
```
*Each time you run this, a new node appears on the dashboard.*

### OPTION B: Kubernetes Demo Mode (Scale)

**Best for:** Showing off 50+ nodes and Cloud Native architecture.

**Prerequisites:** Docker & Kind (Kubernetes in Docker).

#### 1. Run the Demo Script (Auto-builds & Deploys)
```bash
./demo.sh
```

#### 2. Connect Dashboard (Tunneling required for K8s)
```bash
kubectl port-forward svc/backend 8000:8000
```
*(Then in a separate terminal):*
```bash
cd web-dashboard/client && npm start
```

#### 3. ✨ The Magic Trick (Scale Up)
Run this to spawn 20 GPU nodes instantly:
```bash
kubectl scale deployment gpu-agents --replicas=20
```

---

## 🛠️ Manual Task Commands

If you prefer to run components individually (e.g., for debugging), use the `Taskfile`:

| Command | Description |
| :--- | :--- |
| `task setup` | Installs Python requirements, Node modules, and Redis. |
| `task start-db` | Starts the Redis database background service. |
| `task start-server` | Runs the Python FastAPI Orchestrator (Port 8000). |
| `task start-web` | Runs the Node.js BFF server (Backend for Frontend). |
| `task start-client` | Runs the React Dashboard (Port 3000). |
| `task start-agent` | Spawns a single GPU Worker Agent. |

---

## 🔌 API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Health check (returns system and Redis status). |
| `GET` | `/api/nodes` | Returns a list of all active nodes and their metrics. |
| `GET` | `/api/stats` | Returns aggregate cluster statistics (total nodes, memory, utilization, etc.). |
| `POST` | `/api/heartbeat` | Used by Agents to register/update their status. |

---

## 📂 Project Structure

```text
.
├── .devcontainer.json  # VS Code Dev Container configuration
├── Dockerfile          # Dev Container Dockerfile
├── Dockerfile.python   # Production Python build (for K8s)
├── README.md           # This file
├── Taskfile.yml        # Task automation (setup, start, test)
├── requirements.txt    # Python dependencies
├── demo.sh             # K8s Demo Automation Script
├── launch.sh           # Local Dev startup script
├── k8s/
│   └── cluster.yml     # Kubernetes deployment manifests
├── src/
│   ├── agent.py        # GPU Worker Logic
│   └── server.py       # FastAPI Backend Logic
├── tests/
│   └── test_core.py    # Unit tests
└── web-dashboard/
    ├── server.js       # Node.js BFF server
    ├── package.json    # BFF dependencies
    └── client/         # React Frontend Source Code
```

---

## 🐛 Troubleshooting

**"Redis connection failed"**
- Ensure Redis is running: `task start-db`
- If using K8s, ensure the tunnel is open (`kubectl port-forward...`)

**"Module not found"**
- You might have rebuilt the container. Run `task setup` again to reinstall libraries.

**Dashboard shows "Connecting..." forever**
- Check if the backend is running at `http://localhost:8000`.
- Ensure no errors in the terminal running `server.py`.

**K8s: "Connection refused"**
- If `./demo.sh` fails, run `kind delete cluster` and try again.
- Ensure you are not on a restricted corporate VPN.
