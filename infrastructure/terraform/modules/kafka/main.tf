variable "prefix" { default = "chronos" }
variable "cloud" { default = "local" }
resource "terraform_data" "bus" { input = "${var.prefix}-kafka-${var.cloud}" }
output "endpoint" { value = var.cloud == "local" ? "redpanda:9092" : "${var.prefix}-kafka.${var.cloud}" }