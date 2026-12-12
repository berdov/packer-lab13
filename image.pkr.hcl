packer {
  required_plugins {
    qemu = {
      version = "= 1.1.1"
      source  = "github.com/hashicorp/qemu"
    }
    ansible = {
      version = "= 1.1.3"
      source  = "github.com/hashicorp/ansible"
    }
  }
}

variable "base" {
  type    = string
  default = "../base.img"
}
variable "checksum" {
  type    = string
  default = "sha256:50e24e1fb79e89116e939d90aa7738f7af48c442fa1bc2510131e0b39c50348e"
}
source "qemu" "web" {
  iso_url              = var.base
  iso_checksum         = var.checksum
  disk_image           = true
  format               = "qcow2"
  disk_size            = "8G"
  output_directory     = "output"
  vm_name              = "web.qcow2"
  qemu_binary          = "qemu-system-aarch64"
  machine_type         = "virt"
  accelerator          = "hvf"
  cpu_model            = "host"
  cpus                 = 2
  memory               = 2048
  headless             = true
  disable_vnc          = true
  disk_interface       = "virtio"
  net_device           = "virtio-net-pci"
  ssh_username         = "ubuntu"
  ssh_private_key_file = ".local/build"
  ssh_timeout          = "6m"
  shutdown_command     = "sudo sh -c 'cloud-init clean --logs --machine-id && rm -f /home/ubuntu/.ssh/authorized_keys /etc/ssh/ssh_host_* && poweroff'"
  qemuargs = [
    ["-bios", "/opt/homebrew/share/qemu/edk2-aarch64-code.fd"],
    ["-drive", "file=output/web.qcow2,format=qcow2,if=virtio"],
    ["-drive", "file=.local/build.iso,format=raw,if=virtio,readonly=on"],
    ["-serial", "file:.local/build-console.log"],
    ["-display", "none"]
  ]
}
build {
  sources = ["source.qemu.web"]
  provisioner "ansible" {
    playbook_file   = "prepare.yml"
    user            = "ubuntu"
    use_proxy       = false
    extra_arguments = ["--private-key", ".local/build"]
  }
}
