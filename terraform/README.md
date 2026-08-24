# Terraform diagram

This directory is a **picture** of the lab, written in HCL so a
platform review can read the topology the same way it reads a module.

There is no `provider "aws"`. There is no backend. There is nothing to
apply. `terraform apply` against a cloud account is out of scope and
out of budget for this thesis.

```bash
terraform init -backend=false
terraform validate
terraform output          # after a local-only init, if you want the JSON
```

The live proof is still `make gameday` in the repository root.

| Output | Value |
|---|---|
| `production_rto` | `[FILL IN]` |
| `production_monthly_cost` | `[FILL IN]` |
| `forbidden_claim` | `active-active with 30s RTO` |

If you need two real regions, that is a different change request, with
an invoice and a drill date. It is not this file.
