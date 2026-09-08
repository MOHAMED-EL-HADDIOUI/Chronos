variable "prefix" { default = "chronos" }
variable "cloud" { default = "local" }
resource "terraform_data" "db" { input = "${var.prefix}-pg-${var.cloud}" }
output "endpoint" { value = var.cloud == "local" ? "postgres:5432" : "${var.prefix}-pg.${var.cloud}" }