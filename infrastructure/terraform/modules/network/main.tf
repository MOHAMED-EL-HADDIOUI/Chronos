variable "prefix" { default = "chronos" }
resource "terraform_data" "vpc" { input = "${var.prefix}-vpc" }
output "id" { value = terraform_data.vpc.id }