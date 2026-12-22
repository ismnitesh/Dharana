# Document the on-demand pilot

Base origin/main 2ac1d59. Milestone 3.1.3 covers a personal Mumbai test host.

1. Record the proposed topology and alternatives in ADR-0015. Link the ADR
   from the documentation index, architecture and roadmap.
2. Describe the planned lifecycle in DEPLOYMENT.md and replace the illustrative
   Lightsail budget in READINESS.md with reproducible EC2 estimates.
3. Check links, budget arithmetic and documentation scope. Run formatting,
   lint, mypy, pytest and Gitleaks. Submit for independent review.

No provisioning, configuration changes, DNS updates or paid calls.
