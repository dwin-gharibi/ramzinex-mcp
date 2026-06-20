variable "kubeconfig_path" {
  description = "Path to the kubeconfig file."
  type        = string
  default     = "~/.kube/config"
}

variable "kube_context" {
  description = "kubeconfig context to use (empty = current-context)."
  type        = string
  default     = ""
}

variable "namespace" {
  description = "Namespace to deploy ramzinex-mcp into."
  type        = string
  default     = "ramzinex-mcp"
}

variable "image" {
  description = "Container image for ramzinex-mcp."
  type        = string
  default     = "ghcr.io/ramzinex-mcp/ramzinex-mcp:latest"
}

variable "replicas" {
  description = "Number of replicas."
  type        = number
  default     = 2
}

variable "default_instance" {
  description = "Name of the instance used when a tool omits 'instance'."
  type        = string
  default     = "default"
}

variable "log_level" {
  description = "Log level for the server."
  type        = string
  default     = "INFO"
}

variable "instances" {
  description = "Map of named Ramzinex instances to their config."
  type = map(object({
    public_base_url    = string
    private_base_url   = string
    api_version        = optional(string, "v1.0")
    api_token          = optional(string, "")
    api_key            = optional(string, "")
    secret             = optional(string, "")
    auth_header_name   = optional(string, "Authorization2")
    send_x_api_key     = optional(bool, true)
    enable_trading     = optional(bool, false)
    enable_withdrawals = optional(bool, false)
    account_control    = optional(bool, false)
    read_only          = optional(bool, false)
  }))
  sensitive = true

  default = {
    default = {
      public_base_url    = "https://publicapi.ramzinex.com"
      private_base_url   = "https://ramzinex.com"
      api_version        = "v1.0"
      api_token          = ""
      api_key            = ""
      secret             = ""
      send_x_api_key     = false
      enable_trading     = false
      enable_withdrawals = false
      read_only          = false
    }
  }
}
