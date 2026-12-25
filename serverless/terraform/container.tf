variable "registry_id" { type = string }
variable "runner_id" { type = string }
resource "yandex_serverless_container" "hello" {
  name               = "pr05-hello"
  memory             = 128
  service_account_id = var.runner_id
  image { url = "cr.yandex/${var.registry_id}/pr05-hello:latest" }
}
output "container_url" { value = yandex_serverless_container.hello.url }
