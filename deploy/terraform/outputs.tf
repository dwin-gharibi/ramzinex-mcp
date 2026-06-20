output "namespace" {
  description = "Namespace ramzinex-mcp is deployed into."
  value       = kubernetes_namespace.this.metadata[0].name
}

output "service_name" {
  description = "ClusterIP Service name for ramzinex-mcp."
  value       = kubernetes_service.this.metadata[0].name
}

output "instance_names" {
  description = "Names of the configured Ramzinex instances (no tokens)."
  value       = keys(var.instances)
}

output "trading_enabled_instances" {
  description = "Names of instances with order placement/cancellation enabled."
  value       = [for name, cfg in var.instances : name if cfg.enable_trading]
}

output "deployment_name" {
  description = "Deployment name."
  value       = kubernetes_deployment.this.metadata[0].name
}
