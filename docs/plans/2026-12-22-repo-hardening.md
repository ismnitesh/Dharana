# Repository hardening

Base origin/main 6afd91a. Milestone 3.1.1 follow-up.

1. Test direct main push rejection, multi-ref scans and scanner failures.
2. Install a local pre-push guard and extend CI with Ruff security checks and
   redacted history scanning. Keep the existing checkout scan.
3. Document limits, confirm the post-merge alert status, run quality gates
   and get independent review.
