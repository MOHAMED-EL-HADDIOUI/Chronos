terraform { required_version = ">= 1.5" }
variable "cloud" {
  description = "aws|azure|gcp|local"
  default     = "local"
}
variable "prefix" {
  default = "chronos"
}
module "network" {
  source = "./modules/network"
  prefix = var.prefix
}
module "kafka" {
  source = "./modules/kafka"
  prefix = var.prefix
  cloud  = var.cloud
}
module "database" {
  source = "./modules/database"
  prefix = var.prefix
  cloud  = var.cloud
}
module "storage" {
  source = "./modules/storage"
  prefix = var.prefix
  cloud  = var.cloud
}
module "monitoring" {
  source = "./modules/monitoring"
  prefix = var.prefix
}
module "secrets" {
  source = "./modules/secrets"
  prefix = var.prefix
  cloud  = var.cloud
}
output "summary" { value = "chronos ${var.cloud}: net=${module.network.id} kafka=${module.kafka.endpoint} db=${module.database.endpoint}" }
