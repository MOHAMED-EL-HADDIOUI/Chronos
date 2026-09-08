variable "prefix" { default = "chronos" }
variable "cloud" { default = "local" }
resource "terraform_data" "sec" { input = "${var.prefix}-secrets-${var.cloud}" }
output "manager" { value = var.cloud == "local" ? "env-file" : "${var.cloud}-secret-manager" }