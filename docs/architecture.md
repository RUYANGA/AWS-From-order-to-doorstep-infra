# Architecture

Text version of the architecture diagram (the whiteboard is the main deliverable).

```mermaid
flowchart LR
  subgraph Users
    C[Customer browser]
    R[Rider browser]
  end
  subgraph Public["Public (internet-facing)"]
    API[API Gateway HTTP API<br/>JWT on every route]
    COG[Cognito user pool<br/>customers / riders groups]
    AMP[Amplify Hosting]
  end
  subgraph Orders["Orders service"]
    OAPI[orders-api]
    OT[(orders table + stream)]
    OREL[orders-outbox-relay]
    OSU[orders-status-updater]
  end
  BUS{{EventBridge bus<br/>rules, retries, archive}}
  subgraph Deliveries["Deliveries service"]
    DAPI[deliveries-api]
    DT[(deliveries table + stream)]
    DREL[deliveries-outbox-relay]
    DIN[deliveries-intake]
    DCOMP[deliveries-completion]
    S3[(private S3 photo bucket)]
  end
  subgraph Notifications
    RA[rider-alerts] --> RT[Rider SNS topic]
    CA[customer-alerts] --> CT[Customer SNS topic<br/>filter per customer]
  end

  C --> API
  R --> API
  C -. sign in .-> COG
  R -. sign in .-> COG
  C -. load app .-> AMP
  API --> OAPI --> OT --> OREL --> BUS
  API --> DAPI
  BUS -->|OrderPlaced via queue+DLQ| DIN --> DT
  BUS -->|OrderPlaced via queue+DLQ| RA
  R -->|pre-signed POST| S3
  S3 -->|Object Created via queue+DLQ| DCOMP --> DT
  DT --> DREL --> BUS
  BUS -->|OrderDelivered via queue+DLQ| OSU --> OT
  BUS -->|OrderCompleted / CustomerRegistered via queue+DLQ| CA
```

Every arrow out of the bus lands in that consumer's own SQS queue (14-day
retention, 10 attempts, then its dead-letter queue). See the README for what
happens when each part fails.
