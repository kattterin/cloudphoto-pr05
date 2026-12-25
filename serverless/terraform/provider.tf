terraform {
  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = "~> 0.260"
    }
  }
}

provider "yandex" {
  service_account_key_file = pathexpand("~/cl/keys/terraform.json")
  folder_id                = "b1gueob0g7cdri2n6fob"
}
