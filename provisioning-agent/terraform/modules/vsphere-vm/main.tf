# Module vSphere VM paramétré — appelé par l'agent avec des variables validées.
# Provisionne une VM par CLONAGE d'un template existant dans le vCenter cible.
# Même principe que les modules AWS : le module enfant déclare ses
# required_providers mais ne configure pas le provider (connexion/credentials
# vivent dans le root généré par l'agent).
terraform {
  required_providers {
    vsphere = {
      source  = "hashicorp/vsphere"
      version = "~> 2.0"
    }
  }
}

# --- Résolution de l'inventaire vCenter (data sources) ---
data "vsphere_datacenter" "dc" {
  name = var.datacenter
}

data "vsphere_datastore" "ds" {
  name          = var.datastore
  datacenter_id = data.vsphere_datacenter.dc.id
}

data "vsphere_resource_pool" "pool" {
  name          = var.resource_pool
  datacenter_id = data.vsphere_datacenter.dc.id
}

data "vsphere_network" "net" {
  name          = var.network
  datacenter_id = data.vsphere_datacenter.dc.id
}

data "vsphere_virtual_machine" "template" {
  name          = var.template
  datacenter_id = data.vsphere_datacenter.dc.id
}

# --- VM clonée depuis le template ---
resource "vsphere_virtual_machine" "this" {
  name             = var.name
  resource_pool_id = data.vsphere_resource_pool.pool.id
  datastore_id     = data.vsphere_datastore.ds.id

  num_cpus = var.num_cpus
  memory   = var.memory_mb

  # Système invité et type SCSI hérités du template.
  guest_id  = data.vsphere_virtual_machine.template.guest_id
  scsi_type = data.vsphere_virtual_machine.template.scsi_type

  # Traçabilité (vSphere n'a pas de tags clé/valeur simples comme AWS).
  annotation = "ManagedBy=provisioning-agent; Environment=${var.environment}; Requester=${var.requester}"

  network_interface {
    network_id   = data.vsphere_network.net.id
    adapter_type = data.vsphere_virtual_machine.template.network_interface_types[0]
  }

  disk {
    label            = "disk0"
    size             = var.disk_gb
    eagerly_scrub    = data.vsphere_virtual_machine.template.disks.0.eagerly_scrub
    thin_provisioned = data.vsphere_virtual_machine.template.disks.0.thin_provisioned
  }

  clone {
    template_uuid = data.vsphere_virtual_machine.template.id
  }
}
