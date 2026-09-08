variable "prefix" { default = "chronos" }
resource "terraform_data" "mon" { input = "${var.prefix}-mon" }
output "grafana" { value = "grafana:3000" }