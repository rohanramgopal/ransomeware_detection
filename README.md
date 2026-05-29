# Ransom-Shield 🛡️

*Developed by Rohan Ramgopal*

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](#)
[![Python Version](https://img.shields.io/badge/python-3.8%20%7C%203.9%20%7C%203.10%20%7C%203.11-blue.svg)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Security Status](https://img.shields.io/badge/security-hardened-cyan.svg)](#)
[![Dashboard](https://img.shields.io/badge/UI-glassmorphism-ff69b4.svg)](#)

**Ransom-Shield** is a premium, real-time Ransomware Detection and Automated Remediation platform. It combines high-fidelity virtual system modeling, a Shannon-entropy file behavioral analyzer, decoy honeytoken tripwires, threat intelligence URL reputation engines, and a unified, responsive glassmorphic Security Operations Center (SOC) dashboard.

---

## 🏗️ Architecture & Operations Flow

Ransom-Shield processes live workstation activity through a low-latency security pipeline, computing risk indicators, and triggering instant kernel-level quarantines:

```mermaid
graph TD
    %% Define Nodes
    A["💻 Virtual Workstation"] -->|"I/O Write Operations"| B["🛡️ Filter Driver (Lock-Guard)"]
    B -->|"Heuristics Engine"| C{"🔍 Risk Scoring"}
    
    C -->|"1. Honeytoken Hit?"| D["🚨 Tripwire Trigger (Score 100%)"]
    C -->|"2. Shannon Entropy > Threshold?"| E["⚡ High Entropy Alert"]
    C -->|"3. Write Rate Limit Exceeded?"| F["⏳ Anomaly Alert"]
    
    D --> G["🛑 Mitigation Controller"]
    E --> G
    F --> G
    
    G -->|"Kill Thread"| H["💀 Terminate Process (wannacry_v3.exe)"]
    G -->|"Recover Files"| I["💾 Restore VSS Shadow Backups"]
    
    %% Style & Color Customizations
    style A fill:#0f172a,stroke:#3b82f6,stroke-width:2px,color:#fff
    style B fill:#0f172a,stroke:#10b981,stroke-width:2px,color:#fff
    style C fill:#1e1b4b,stroke:#a855f7,stroke-width:2px,color:#fff
    style D fill:#7f1d1d,stroke:#f87171,stroke-width:2px,color:#fff
    style E fill:#7f1d1d,stroke:#f87171,stroke-width:2px,color:#fff
    style F fill:#78350f,stroke:#fbbf24,stroke-width:2px,color:#fff
    style G fill:#064e3b,stroke:#34d399,stroke-width:2px,color:#fff
    style H fill:#991b1b,stroke:#ef4444,stroke-width:2px,color:#fff
    style I fill:#1e3a8a,stroke:#60a5fa,stroke-width:2px,color:#fff
```

---

## ⚡ Core Features

- **Virtual Filesystem Sandbox**: Fully simulated local storage namespace featuring standard document repositories, Pictures folders, development sandboxes, and hidden high-security zones.
- **Shannon Entropy Analysis**: Dynamically reads entropy level of active file buffers. Normal changes range `3.5 - 5.0 H`; compressed/encrypted ransomware outputs spike to `> 6.0 H`.
- **Honeytoken Decoys**: Decoy config files (e.g., `secure/honeytoken_api_keys.conf`) act as system-wide landmines. Touch them, and the offending process is instantly quarantined.
- **Threat Intel URL Scanner**: Paste external URLs to query reputation databases, parsing query string heuristics and domain namespaces for malicious Command-and-Control (C2) hosts.
- **Automated Rollback Engine**: Leveraging persistent Shadow Copies to silently restore damaged, modified, or encrypted records back to their healthy states in milliseconds.
- **Unified Glassmorphic SOC Panel**: Dark-mode console with interactive file status matrix tiles, active processes status lists, live-updating SVG threat scoring graphs, and tuning configurations.

---

## 🚀 Setup & Execution Guide

### Prerequisites
- Python 3.8+
- Flask (installed automatically via requirements)

### Installation
1. Clone the repository and navigate to the directory:
   ```bash
   git clone https://github.com/rohanramgopal/ransomware_detection.git
   cd ransomware_detection
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Execution
1. Run the Flask development server:
   ```bash
   python app.py
   ```
2. Open your web browser and navigate to:
   [**http://127.0.0.1:5050**](http://127.0.0.1:5050)
3. Enter the default operator credentials to sign in:
   - **Username**: `admin`
   - **Password**: `password123`

---

## 🧪 Simulation Runbook

1. **Verify Benign Workloads**: Click **Run Normal Simulation** in the header. The system spins up the standard compiler process, performing normal write transactions. Watch the live terminal track safely.
2. **Execute Attacks**: Click **Trigger Ransomware Attack**. The malicious `wannacry_v3.exe` process will spin up, scan directories, and begin file modifications:
   - Once it accesses a Honeytoken file or violates Shannon-entropy limits, Ransom-Shield triggers an alert.
   - The thread is killed (`TERMINATED` state in the Process Monitor).
   - Backups are restored automatically.
3. **Scan Target URLs**: Type a URL inside the Threat Intelligence Scanner panel. Example clean site: `https://github.com`. Example C2: `http://wannacry-payment-portal.onion/index.php`. Review domain warnings and MITRE ATT&CK mappings.

---

## 👤 Author

- **Rohan Ramgopal** - [GitHub Profile](https://github.com/rohanramgopal)
