# 🎯 Job Scout AI — Web UI (Module C)

> Interactive Streamlit interface for the Job Scout AI multi-agent system.  
> **Course:** AAI 5025 | **University:** Northeastern University

---

## Overview

This module provides the **user-facing web interface** for the Job Scout AI platform. It sends job searches to Module D and interview answers to Agent 2.

### Features

- **Job Search Dashboard** — Enter location, keywords, and number of results to discover relevant tech internships
- **Resume Upload & Parsing** — Upload a PDF or TXT resume; the app extracts text automatically for personalized results
- **Interactive Job Cards** — View job listings with skill badges, company info, summaries, and direct apply links
- **AI Interview Prep Chat** — Select any job and generate tailored interview questions with a ChatGPT-like interface
- **Graceful Error Handling** — Input validation, retries, and demo data on Module D connection errors
- **Connection Status Indicator** — Live server (green) vs demo mode (yellow) shown in sidebar

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Streamlit 1.x |
| PDF Parsing | PyPDF2 |
| HTTP Client | Requests |
| Data Display | Pandas |
| Styling | Custom CSS |
| Deployment | Docker + Linode |

---

## Quick Start

### Option 1: Local Development

```bash
# 1. Clone the repository
git clone https://github.com/SimonShenhw/jobscout-ai-fullstack.git
cd jobscout-ai-fullstack/frontend_ui

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate        # Mac/Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

The app will open at `http://localhost:8501`

### Option 2: Docker

From `frontend_ui/`, run the following commands.

```bash
# Build the image
docker build -t job-scout-ui .

# Run the container
docker run -p 8501:8501 job-scout-ui
```

---

## Project Structure

```
frontend_ui/
├── streamlit/
│   └── config.toml          # Copy to .streamlit/config.toml to use the theme
├── app.py                   # Main Streamlit application
├── api_client.py            # API client with retry logic & mock data
├── style.css                # Custom CSS for professional styling
├── requirements.txt         # Python dependencies
├── Dockerfile               # Container configuration
├── .dockerignore            # Docker build exclusions
└── README.md                # This file
```

---

## API Integration

See the [API endpoints](../README.md#api-endpoints) for response fields.

### 1. Job search (Module D)

```http
POST http://127.0.0.1:8082/api/v1/run_pipeline
Content-Type: application/json

{"keywords": "intern", "location": "Boston", "num_results": 2, "resume_text": "Python"}
```

### 2. Interview feedback (Agent 2)

```http
POST http://127.0.0.1:8081/api/v1/feedback
Content-Type: application/json

{"question": "Tell me about yourself", "answer": "I am..."}
```

---

## Configuration

Set `PIPELINE_URL` and `AGENT2_URL` in the frontend environment to override these local defaults.

```text
PIPELINE_URL=http://127.0.0.1:8082
AGENT2_URL=http://127.0.0.1:8081
```

---

## Deployment on Linode

```bash
# 1. SSH into your Linode server
ssh root@<linode-ip>

# 2. Clone the repo
git clone https://github.com/SimonShenhw/jobscout-ai-fullstack.git
cd jobscout-ai-fullstack/frontend_ui

# 3. Build and run with Docker
docker build -t job-scout-ui .
docker run -d -p 8501:8501 --restart unless-stopped job-scout-ui
```

The UI will be accessible at `http://<linode-ip>:8501`

---

## Author

**Module C — Web UI (Streamlit)**  
AAI 5025 — Northeastern University