# Secure 3-Tier SaaS Metrics API on AWS ECS Fargate

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![AWS](https://img.shields.io/badge/AWS-232F3E?style=for-the-badge&logo=amazon-aws&logoColor=white)](https://aws.amazon.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

A dockerized cloud-native backend application designed to ingest SaaS financial transactions and dynamically compute key metrics like **LTV/CAC ratio** (Customer Lifetime Value to Customer Acquisition Cost), a critical health indicator for subscription-based businesses.

The application is architected to run in a secure, high-availability **3-Tier Virtual Private Cloud (VPC)** on **AWS**, leveraging serverless container orchestration with **ECS Fargate**, an **Application Load Balancer (ALB)**, and a **Neon.tech Cloud PostgreSQL** database.

---

## 🏗️ Architecture Design

The architecture isolates each component into different logical network layers (tiers) across multiple Availability Zones to ensure zero direct external exposure of backend and database servers, implementing maximum security best practices:

```mermaid
flowchart TD
    subgraph AWS Cloud
        subgraph VPC ["VPC (10.0.0.0/16)"]
            IGW[Internet Gateway] <--> PublicSubnets
            
            subgraph PublicSubnets ["Tier 1: Public Subnets (Ports 80/443)"]
                ALB[Application Load Balancer]
            end

            subgraph PrivateSubnets ["Tier 2: Private Subnets (App Backend)"]
                ECS[AWS ECS Task: FastAPI App]
                NAT[NAT Gateway]
            end
            
            ALB -->|Routs Traffic| ECS
            ECS -->|Secure Internet Egress| NAT
            NAT -->|Egress Route| IGW
        end
    end
    
    IGW -->|Secure Connection| Neon[(Neon.tech: Cloud PostgreSQL)]
    ECS -.->|SSL Secured DB Connection| Neon
    User[User / Client] <-->|HTTP Requests| ALB
```

### Architectural Breakdown:
1. **Tier 1: Public Layer (ALB)**
   * Houses the Application Load Balancer. It is the only entry point from the internet and forwards requests to the private application layer.
2. **Tier 2: Private Layer (ECS Fargate)**
   * Hosts the serverless containerized FastAPI application. Contained inside private subnets, these containers have no public IP addresses. They access the internet securely for pulling images or connecting to the cloud database via a **NAT Gateway**.
3. **Tier 3: Database Layer (Neon Cloud PostgreSQL)**
   * A relational PostgreSQL instance hosted on Neon.tech. The application uses a database connection string with mandatory SSL encryption (`sslmode=require`) to guarantee data transport security.

---

## 🚀 Features

* **Dockerized Microservice**: Optimized multi-stage/slim Docker container for production usage.
* **Resilient Startup**: Self-healing database initialization logic that retries connections up to 5 times (avoiding container crashes if the database takes time to wake up).
* **Automated URL Normalization**: Automatically converts legacy `postgres://` connection prefixes to SQLAlchemy 1.4+ compatible `postgresql://`.
* **SaaS Analytics Engine**: Dynamically calculates Total Revenue, Average CAC, Average LTV, and LTV-to-CAC ratio, giving instant health evaluations (Goal: Ratio $\ge$ 3).

---

## 💻 Local Quickstart

### Prerequisites
* [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed.
* [Git](https://git-scm.com/) installed.

### 1. Clone the repository
```bash
git clone <your-repository-url>
cd "AWS VPC + Docker"
```

### 2. Run with Docker Compose
To build and launch the API alongside a local isolated PostgreSQL instance, run:
```bash
docker compose up --build
```

### 3. Verify Local Execution
Open your browser or run HTTP requests to:
* **Health Check**: `http://localhost:8080/health`
* **Metrics Dashboard**: `http://localhost:8080/metrics`

You can send a test transaction via terminal (PowerShell example):
```powershell
Invoke-RestMethod -Uri "http://localhost:8080/transactions" -Method Post -Body '{"client": "Local Corp", "amount": 10000, "cac": 100, "ltv": 450}' -ContentType "application/json"
```

---

## ☁️ Cloud Deployment Blueprint

For a complete production setup on AWS:

1. **Docker Registry (ECR)**: Create an ECR repository and push the compiled image:
   ```bash
   docker build --platform linux/amd64 -t saas-api-repo .
   docker tag saas-api-repo:latest <ACCOUNT_ID>.dkr.ecr.eu-north-1.amazonaws.com/saas-api-repo:latest
   docker push <ACCOUNT_ID>.dkr.ecr.eu-north-1.amazonaws.com/saas-api-repo:latest
   ```
2. **Virtual Private Cloud (VPC)**: Set up 6 subnets across 2 AZs: 2 Public (ALB), 2 Private (ECS Fargate), 2 Isolated (RDS/DB). Link Public Subnets to an Internet Gateway and map Private Subnets to a NAT Gateway.
3. **Security Groups**: 
   * **ALB SG**: Inbound HTTP/HTTPS from `0.0.0.0/0`.
   * **ECS SG**: Inbound TCP Port 80 restricted to **ALB SG** source only.
4. **ECS Task Definition**: Configured for Fargate (0.25 vCPU, 512MB RAM), mapping the `DATABASE_URL` environment variable containing the Neon.tech connection string.
5. **ECS Service**: Deployed inside private subnets, mapped to the Target Group of the ALB, using target port 80 and the ALB's existing listener.

---

## 📡 API Endpoints

### 1. Health Check
Checks if the API container is running and healthy.
* **Method**: `GET`
* **Path**: `/health`
* **Response**:
  ```json
  {
    "status": "healthy",
    "timestamp": 1781004682.419
  }
  ```

### 2. Ingest Transaction
Saves a new business transaction into the relational database.
* **Method**: `POST`
* **Path**: `/transactions`
* **Headers**: `Content-Type: application/json`
* **Body**:
  ```json
  {
    "client": "Acme Corp",
    "amount": 25000.0,
    "cac": 140.0,
    "ltv": 580.0
  }
  ```
* **Response**:
  ```json
  {
    "message": "Transacción guardada",
    "transaction_id": 1
  }
  ```

### 3. Retrieve Metrics
Returns the dynamic SaaS financial overview, including the key LTV/CAC viability ratio.
* **Method**: `GET`
* **Path**: `/metrics`
* **Response**:
  ```json
  {
    "num_transactions": 3,
    "total_revenue": 132000.0,
    "average_cac": 186.67,
    "average_ltv": 623.33,
    "ltv_to_cac_ratio": 3.34,
    "health_status": "Excellent"
  }
  ```
  *(Returns `Needs optimization` if LTV/CAC ratio is less than 3).*

---

## 📁 Repository Structure
```text
├── app/
│   ├── main.py            # FastAPI Application & Database initialization logic
│   └── requirements.txt   # Python Dependencies
├── Dockerfile             # Production ready multi-stage container configuration
├── docker-compose.yml     # Local orchestration (API + PostgreSQL instance)
└── README.md              # Project documentation
```

---

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
