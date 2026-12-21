# Smart Park — *I Giganti della Sila* (Edge-to-Cloud IoT & AI Platform)

An end-to-end **Edge-to-Cloud Smart Park** prototype developed by a 7-member team for the **I Giganti della Sila** nature reserve in Calabria, Italy (*Distributed Systems, Cloud and Edge Computing*, University of Calabria, Academic Year 2025/2026).

The system combines industrial IoT sensing, edge computing, cloud orchestration, machine learning trail recommendations, Digital Twin integration, and a Retrieval-Augmented Generation (RAG) virtual assistant to support environmental monitoring, visitor guidance, and park administration.

---

## System Overview (Full Team Project)

- **Edge & Sensing Layer:** Industrial **Robustel S6000U** environmental sensors (temperature, humidity, atmospheric pressure, luminosity, vibration, noise) connected via **RS485 / Modbus RTU** to **Robustel EG5120** gateways running **AWS IoT Greengrass**, **Node-RED**, local **InfluxDB**, and **Grafana**.
- **Secure Connectivity:** Encrypted **MQTTv5 over TLS (port 8883)** with X.509 certificate authentication using `smartpark/telemetry/+` and `smartpark/events/+` topics.
- **ML Trail Vibe Classification & Recommendation:** A **Random Forest** model trained on Open Meteo weather data labeled via Gaussian Mixture Model (GMM) into 6 trail vibe tags (e.g., *Frosty*, *Brisk*), combined with Content-Based Filtering to match visitor preferences.
- **Edge-Cloud Offloading:** A *"Cloud-as-a-Fallback"* hybrid pipeline. Inference runs locally on the edge gateway under normal conditions and automatically offloads to a containerized **AWS Lambda** function (`public.ecr.aws/lambda/python:3.12`) when gateway **RAM exceeds 80%**.
- **Cloud Backend & Applications:**
  - **AWS Lambda** (`digitalTwin2 AWS`, `SmartParkOffloading Function`, `SmartParkMasterFunction`)
  - **Amazon ECS (Fargate)**, **Amazon ECR**, and **Application Load Balancer (ALB)** for the FastAPI and admin dashboard services
  - **Amazon DynamoDB** (`smartpark_users`, `smartpark_chats`, and recommendation/notification tables), **InfluxDB Cloud** (`Weather_data` bucket), **IoT Analytics**, **Amazon CloudWatch**, **Amazon SNS**
  - **Amazon API Gateway** (`smartpark_API`) and **Amazon Cognito** (`SmartPark-Users`)
  - **Visitor Mobile App** and **Administrator Monitoring Dashboard**
- **Digital Twin Integration:** **Eclipse Ditto** subscribing to telemetry (`smartpark/telemetry/+`) and publishing remote commands to events (`smartpark/events/+`).
- **Virtual Assistant:** RAG-based conversational park guide powered by **ChromaDB**, `all-MiniLM-L6-v2` embeddings, and **Llama 3.3 70B** via the **Groq API**, deployed on **Amazon EC2**.

---

## My Contributions

Within this 7-member team project, my individual technical contributions focused on:

1. **End-to-End RAG-Based AI Park Assistant (`chatbot/`)**
   - **Data Collection (`scrap.py`):** Scraped, cleaned (removing boilerplate/navigation tags), and translated Italian content to English from 5 public sources (official FAI pages, Calabria Straordinaria, Komoot, and Italian Wikipedia) using `BeautifulSoup` and `deep-translator`.
   - **Knowledge Base & Indexing (`rag_knowledge_base_creation.py`):** Combined **5 curated anchor documents** (reserve identity, nature guide, Casino Mollo history, visiting hours/tickets, directions) with scraped chunks, applied MD5 deduplication and boilerplate filtering, embedded text using `sentence-transformers/all-MiniLM-L6-v2`, and persisted the vector store in **ChromaDB**.
   - **Backend API & Guardrails (`api_server.py`):** Built the **FastAPI** `POST /chat` service with regex-based entity alias normalization (mapping variants like *"the park"*, *"Casino Mollo"*, and *"Sila Giants"* to `"I Giganti della Sila"` while avoiding overwriting *"Sila National Park"*), top-`k=5` retrieval, **Groq Llama 3.3 70B** generation (`temperature=0.1`), prompt-injection grounding instructions, graceful contact fallback, and non-blocking logging to **Amazon DynamoDB** (`smartpark_chats`, `eu-north-1`).
2. **Amazon EC2 Deployment**
   - Provisioned and configured an Ubuntu 24.04 LTS **`t3.micro`** EC2 instance (`smart_park_chatbot`) in `eu-north-1`, installed CPU-only PyTorch and Python dependencies inside a virtual environment, exposed the FastAPI service on port `8000`, and kept it running persistently using `screen`. *(Detailed setup screenshots and instance identifiers are intentionally omitted from the public repository for security.)*
3. **AWS IoT Cloud Services**
   - **AWS IoT Core:** Configured the managed MQTTv5 broker over TLS (`8883`) with X.509 certificate-based authentication and IoT policies (`Connect`, `Publish`, `Subscribe`, `Receive`) for `smartpark/telemetry/+` and `smartpark/events/+`.
   - **AWS IoT Rules Engine:** Configured the SQL routing rule (`SELECT * FROM 'smartpark/telemetry/#'`) forwarding gateway telemetry streams to downstream cloud processing.
   - **AWS IoT Device Shadow:** Configured persistent JSON device shadows (`reported` state: `temperature`, `humidity`, `noise`, `pressure`) so the last valid sensor state remains accessible during intermittent outdoor connectivity.

*(All other modules—field sensing/Node-RED, Random Forest training, Lambda Docker offloading, ECS/Fargate setup, Eclipse Ditto, mobile/admin UIs, and EdgeCloudSim simulation—were developed by fellow team members.)*

---

## Architecture Visuals

### AWS Cloud Layer
![AWS Cloud Architecture](docs/images/aws_cloud_architecture.webp)

*Note: Time-series cloud storage uses **InfluxDB Cloud** (labeled slightly incorrectly as `InfluxD8` in the slide graphic).*

### RAG Conversational Assistant Pipeline
![RAG Chatbot Flow](docs/images/rag_chatbot_flow.webp)

*Note: In the implemented prototype, retrieval queries a curated and scraped **ChromaDB** knowledge base (rather than live sensor feeds) to ground responses and reduce hallucinations.*

---

## System Performance & Evaluation Results

### 1. Technical Report Specifications (`docs/Distributed_System_Documentation.pdf`)
- **QoS Indicators (Appendix C — Smart Object Domain Model, Fig. 9):**
  - **ML / Environmental Monitoring Accuracy:** `95%` (consistent with Slide 10 of the architecture deck)
  - **Gateway Sensor Acquisition (`SensorDataGateway`):** `200 ms – 0.99 s`
  - **Edge Vibe-Tag Inference (`InferenceVibeTag`):** `dynamic`
  - **Virtual Assistant Responsiveness (`InteractiveAssistance`):** `Realtime`
- **Edge-Cloud Offloading Policy (Sec. 4.5 & Appendix B):** Automatic cloud fallback triggers when gateway **RAM usage exceeds `80%`**.
- **Qualitative EdgeCloudSim Findings (Sec. 4.8):** Confirmed improved responsiveness via reduced edge service latency, enhanced resource efficiency through selective offloading, scalability across infrastructure configurations, and service continuity during connectivity gaps.
- **Prototype Status (Sec. 5):** Visitor assistance, recommendation services, and AI interaction are validated at prototype level; larger datasets and extended field deployment are planned as future work.

### 2. EdgeCloudSim Quantitative Simulation Summary
*(From the team's EdgeCloudSim summary slides referenced by Sec. 4.8 of the report; `TWO_TIER` policy, `100` tasks, anomaly threshold `0.4` — `GW1: 0.4`, `GW2: 0.3`)*

| Metric / Task Type | Value |
| :--- | :--- |
| **Overall Offloading Split** | `81%` Edge (`81` tasks) · `19%` Cloud (`19` tasks) |
| **Average Service Time** | `661 ms` overall (`~205 ms` Edge vs. `~2,193 ms` Cloud — `10×` faster on Edge; WAN avg delay `~2,044 ms`) |
| `AUGMENTED_REALITY` (`40` tasks) | `40` Edge (`100%`) · `0` Cloud (`0%`) |
| `HEALTH_APP` (`20` tasks) | `20` Edge (`100%`) · `0` Cloud (`0%`) |
| `INFOTAINMENT` (`20` tasks) | `19` Edge (`95%`) · `1` Cloud (`5%`) |
| `HEAVY_COMP` (`20` tasks) | `2` Edge (`10%`) · `18` Cloud (`90%`) |

---

## Repository Structure

```text
smart-park-sila/
├── chatbot/
│   ├── scrap.py                          # Web scraper & IT→EN translator (5 public sources)
│   ├── rag_knowledge_base_creation.py    # Anchor docs + MD5 dedup + MiniLM-L6-v2 + ChromaDB
│   └── api_server.py                     # FastAPI POST /chat + Groq Llama 3.3 + DynamoDB logging
├── docs/
│   ├── Distributed_System_Documentation.pdf
│   └── images/
│       ├── aws_cloud_architecture.webp
│       └── rag_chatbot_flow.webp
├── .gitignore
├── requirements.txt
└── README.md
```

*(Generated artifacts like `chroma_db/` and `sila_park_full_knowledge.json` are excluded via `.gitignore` and reproduced automatically by running the scripts below.)*

---

## Running the Chatbot Locally

```bash
# 1. Create virtual environment & install dependencies
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Add your Groq API key inside chatbot/api_server.py (replacing the "0000000000000" placeholder)
#    (Optionally switch it to os.getenv("GROQ_API_KEY") for production use.)

# 3. Scrape sources & build ChromaDB index
cd chatbot
python scrap.py
python rag_knowledge_base_creation.py

# 4. Run the FastAPI server
uvicorn api_server:app --host 0.0.0.0 --port 8000
```

Test request:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"userID": "demo_user", "message": "What is the most interesting thing about this park?"}'
```

*(If AWS credentials are not configured locally, DynamoDB logging catches the exception and the API still returns the chatbot answer.)*

---

## Related Publication

This prototype is related to our published research on an **Edge-Cloud IoT and Digital Twin architecture** for *I Giganti della Sila* (presented at **IEEE SWC 2026**).
- **Paper (IEEE Xplore / DOI):** `[Add IEEE Xplore / DOI Link Here]`

---

## Security Note
All API keys, X.509 certificates, EC2 IP addresses/instance IDs, SSH keys, university student IDs, and live API Gateway URLs have been removed or redacted prior to publication.
