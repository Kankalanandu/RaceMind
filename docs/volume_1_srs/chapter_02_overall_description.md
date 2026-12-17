# RaceMind – Volume 1: Software Requirements Specification (SRS)

## Chapter 2: Overall Description

### 2.1 Product Perspective & System Architecture
RaceMind is designed as a modular monolith platform that progressively scales. It ingests structured telemetry, timing data, historical race results, and weather feeds through isolated provider adapters into a canonical data model.

```text
                         ┌───────────────────────────┐
                         │       RaceMind Web        │
                         │ React + TypeScript        │
                         └─────────────┬─────────────┘
                                       │ REST / WebSocket
                                       ▼
                         ┌───────────────────────────┐
                         │       API Layer           │
                         │ FastAPI + Pydantic        │
                         └─────────────┬─────────────┘
                                       │
                    ┌─────────────────────────────────────┐
                    │          Application Layer           │
                    │ Domain Services / Use Cases          │
                    └──────────┬──────────┬───────────────┘
                               │          │
               ┌───────────────┘          └────────────────┐
               ▼                                            ▼
      ┌───────────────────┐                       ┌──────────────────┐
      │ Analytics Engine  │                       │ AI / ML Engine   │
      └───────────────────┘                       └──────────────────┘

+-----------------------------------------------------------------------+
|              Data Persistence (PostgreSQL / Redis)                    |
+-----------------------------------------------------------------------+
```

### 2.2 Product Functions Overview
1. **Telemetry & Live Data Ingestion**: Low-latency parsing of lap timing, sector splits, speed traps, tire compounds, and weather telemetry.
2. **Predictive Strategy Engine**: Runs Monte Carlo simulations predicting optimal pit stop laps, tire degradation curves (Soft, Medium, Hard, Intermediate, Wet), undercut/overcut effectiveness, and delta pace.
3. **Digital Twin Telemetry Reconstruction**: Computes dynamic track positions, delta times between drivers, DRS availability windows, and thermal degradation estimates.
4. **Explainable AI (XAI)**: Generates human-understandable explanations detailing *why* a specific strategy recommendation was produced (e.g., "78% probability of overcut success due to clear air in sector 2 and traffic behind Driver X").
5. **AI Race Engineer Chat**: Natural language interface accepting queries such as *"What happens if Hamilton pits on lap 24 under Virtual Safety Car?"* and returning simulation breakdown charts.

### 2.3 User Classes & Characteristics
- **Tier 1 (General Users)**: Non-technical F1 fans using pre-configured Mission Control dashboards during live races. Requires high visual clarity and simple explanations.
- **Tier 2 (Pro Analytics / Researchers)**: Power users building custom scenario branches, tuning simulation variables (e.g., track temp delta, safety car probability weight), and exporting datasets.
- **Tier 3 (Platform Operators)**: System engineers responsible for pipeline health, model updates, dataset re-indexing, and API rate limits.

### 2.4 Operating Environment
- **Server Environment**: Containerized microservices running on Linux (Ubuntu 22.04 LTS / Debian 12) managed via Kubernetes.
- **Database Engine**: PostgreSQL 16 with TimescaleDB extension for time-series telemetry storage, and Redis 7 for real-time state caching.
- **Client Browsers**: Modern web browsers supporting WebGL, WebSockets, and ES6+ (Google Chrome 110+, Mozilla Firefox 110+, Apple Safari 16+, Microsoft Edge 110+).

### 2.5 Assumptions and Dependencies
1. **Data Stream Availability**: Relies on reliable upstream public and commercial Formula 1 timing APIs (e.g., Ergast API, OpenF1 API, official F1 timing feeds).
2. **Network Bandwidth**: Client devices require a minimum download speed of 10 Mbps for smooth real-time multi-stream telemetry and 3D digital twin rendering.
3. **AI Model Dependencies**: Machine Learning predictions depend on pre-trained models using historical F1 datasets (2014–2026 hybrid era telemetry).
