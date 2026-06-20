locals {
  labels = {
    "app.kubernetes.io/name"    = "ramzinex-mcp"
    "app.kubernetes.io/part-of" = "ramzinex-mcp"
  }

  instance_env = merge([
    for name, cfg in var.instances : {
      "RAMZINEX__INSTANCES__${upper(name)}__PUBLIC_BASE_URL"     = cfg.public_base_url
      "RAMZINEX__INSTANCES__${upper(name)}__PRIVATE_BASE_URL"    = cfg.private_base_url
      "RAMZINEX__INSTANCES__${upper(name)}__API_VERSION"         = cfg.api_version
      "RAMZINEX__INSTANCES__${upper(name)}__AUTH_HEADER_NAME"    = cfg.auth_header_name
      "RAMZINEX__INSTANCES__${upper(name)}__SEND_X_API_KEY"      = tostring(cfg.send_x_api_key)
      "RAMZINEX__INSTANCES__${upper(name)}__ENABLE_TRADING"      = tostring(cfg.enable_trading)
      "RAMZINEX__INSTANCES__${upper(name)}__ENABLE_WITHDRAWALS"  = tostring(cfg.enable_withdrawals)
      "RAMZINEX__INSTANCES__${upper(name)}__ACCOUNT_CONTROL"     = tostring(cfg.account_control)
      "RAMZINEX__INSTANCES__${upper(name)}__READ_ONLY"           = tostring(cfg.read_only)
    }
  ]...)

  config_env = merge(local.instance_env, {
    "RAMZINEX__DEFAULT_INSTANCE" = var.default_instance
    "RAMZINEX__LOG_LEVEL"        = var.log_level
  })

  token_env = merge(
    {
      for name, cfg in var.instances :
      "RAMZINEX__INSTANCES__${upper(name)}__API_TOKEN" => cfg.api_token
      if cfg.api_token != ""
    },
    {
      for name, cfg in var.instances :
      "RAMZINEX__INSTANCES__${upper(name)}__API_KEY" => cfg.api_key
      if cfg.api_key != ""
    },
    {
      for name, cfg in var.instances :
      "RAMZINEX__INSTANCES__${upper(name)}__SECRET" => cfg.secret
      if cfg.secret != ""
    },
  )
}

resource "kubernetes_namespace" "this" {
  metadata {
    name   = var.namespace
    labels = local.labels
  }
}

resource "kubernetes_config_map" "this" {
  metadata {
    name      = "ramzinex-mcp-config"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  data = local.config_env
}

resource "kubernetes_secret" "this" {
  metadata {
    name      = "ramzinex-mcp-secrets"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  type = "Opaque"
  data = local.token_env
}

resource "kubernetes_deployment" "this" {
  metadata {
    name      = "ramzinex-mcp"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }

  spec {
    replicas = var.replicas

    selector {
      match_labels = local.labels
    }

    template {
      metadata {
        labels = local.labels
        annotations = {
          "checksum/config" = sha256(jsonencode(local.config_env))
          "checksum/secret" = sha256(jsonencode(local.token_env))
        }
      }

      spec {
        security_context {
          run_as_non_root = true
          run_as_user     = 10001
        }

        container {
          name              = "ramzinex-mcp"
          image             = var.image
          image_pull_policy = "IfNotPresent"
          args = [
            "--transport", "streamable-http",
            "--host", "0.0.0.0",
            "--port", "8000",
          ]

          port {
            name           = "http"
            container_port = 8000
          }

          env_from {
            config_map_ref {
              name = kubernetes_config_map.this.metadata[0].name
            }
          }
          env_from {
            secret_ref {
              name = kubernetes_secret.this.metadata[0].name
            }
          }

          resources {
            requests = {
              cpu    = "50m"
              memory = "128Mi"
            }
            limits = {
              cpu    = "500m"
              memory = "256Mi"
            }
          }

          security_context {
            allow_privilege_escalation = false
            read_only_root_filesystem  = true
            capabilities {
              drop = ["ALL"]
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "this" {
  metadata {
    name      = "ramzinex-mcp"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }

  spec {
    selector = local.labels
    type     = "ClusterIP"

    port {
      name        = "http"
      port        = 80
      target_port = "http"
      protocol    = "TCP"
    }
  }
}
