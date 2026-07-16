output "vm_name" {
  description = "Nom de la VM créée"
  value       = vsphere_virtual_machine.this.name
}

output "vm_id" {
  description = "Identifiant (MOID) de la VM"
  value       = vsphere_virtual_machine.this.id
}

output "default_ip_address" {
  description = "IP principale détectée (si VMware Tools présent)"
  value       = vsphere_virtual_machine.this.default_ip_address
}

output "num_cpus" {
  description = "Nombre de vCPU"
  value       = vsphere_virtual_machine.this.num_cpus
}

output "memory_mb" {
  description = "Mémoire (Mo)"
  value       = vsphere_virtual_machine.this.memory
}

output "power_state" {
  description = "État d'alimentation"
  value       = vsphere_virtual_machine.this.power_state
}
