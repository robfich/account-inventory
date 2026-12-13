<!-- account-inventory -->
## Account inventory

Whenever work adds, changes or removes an external service, API key variable,
hosting, domain, webhook or service-to-service integration, or I put something
off for later, use the account-inventory skill to update the inventory.

The inventory lives in the private repository named by `ACCOUNT_INVENTORY_REPO`.
Attach it with add_repo (access: push) when the skill needs it, and push
inventory commits straight to that repository's default branch: I allow this
for that repository and that file only, in every session.
<!-- /account-inventory -->
