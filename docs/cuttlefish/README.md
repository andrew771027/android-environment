# Cuttlefish provider

Follow the stages in order. Run repository commands from the checkout root inside Ubuntu unless a step names the Mac.

| Stage | Evidence to keep before continuing |
| --- | --- |
| [cf-0.1 Host Virtualization](cf-0.1-host-virtualization.md) | Bootable Ubuntu x86_64 VM, guest resources and filesystem capacity |
| [cf-0.2 Nested Virtualization](cf-0.2-nested-virtualization.md) | KVM API 12 and successful VM creation as the deployment user |
| [cf-0.3 Deployment](cf-0.3-deployment.md) | Verified build, single fleet endpoint, boot log, fingerprint and ABI |

Use the [VMware field note](cuttlefish-vmware-troubleshooting.md) for historical failures and the [test report](../testing.md) for current verification limits.
