variable "image_tag" {
	type = string
}
variable "registry_id" { type = string }
variable "runner_id" { type = string }

variable "access_key" {
  type      = string
  sensitive = true
}

variable "secret_key" {
  type      = string
  sensitive = true
}

resource "yandex_serverless_container" "cloudphoto" {
  name               = "pr05-cloudphoto"
  memory             = 256
  execution_timeout  = "60s"
  service_account_id = var.runner_id

  image {
    url = "cr.yandex/${var.registry_id}/pr05-cloudphoto:${var.image_tag}"

    environment = {
      META_BUCKET           = "itiscl-pr05-photos"
      PHOTOS_BUCKET         = "photos.pr05.itiscl.ru"
      PUBLIC_BASE           = "https://photos.pr05.itiscl.ru"
      AWS_ACCESS_KEY_ID     = var.access_key
      AWS_SECRET_ACCESS_KEY = var.secret_key
    }
  }
}

resource "yandex_serverless_container_iam_member" "public_invoker" {
  container_id = yandex_serverless_container.cloudphoto.id
  role         = "serverless-containers.containerInvoker"
  member       = "system:allUsers"
}

output "container_id" {
  value = yandex_serverless_container.cloudphoto.id
}

output "container_url" {
  value = yandex_serverless_container.cloudphoto.url
}
