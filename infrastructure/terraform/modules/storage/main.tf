variable "prefix" { default = "chronos" }
variable "cloud" { default = "local" }
resource "terraform_data" "lake" { input = "${var.prefix}-lake-${var.cloud}" }
output "bucket" { value = "${var.prefix}-lake" }