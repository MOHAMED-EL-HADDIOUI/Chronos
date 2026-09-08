# AWS reference (primary cloud)
network (VPC) → EKS (managed node groups, 3 AZ) → MSK (Kafka RF=3) / RDS Postgres Multi-AZ + read replica /
ElastiCache Redis Cluster / S3 (bronze/silver/gold/models/checkpoints) / Secrets Manager / AMP+Grafana /
OTel collector. Scaling: HPA + KEDA(MSK lag). HA: PDB/anti-affinity/3AZ. Cost: S3+MSK dominate; estimates in finops.json.
Backup: RDS snapshots + S3 versioning + `chronos backup`. DR: RPO/RTO per docs/RPO_RTO.md.
Azure mapping: AKS/Event Hubs/PostgreSQL Flexible/Redis Cache/Blob/Key Vault. GCP: GKE/Pub/Sub-or-Confluent/Cloud SQL/Memorystore/GCS/Secret Manager.