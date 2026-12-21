# SigmaForge v1.0.0

First public release for local detection engineering practice.

- Generate, validate and revise Sigma YAML with 17 experimental examples.
- Test event and correlation rules against 17 synthetic scenarios. Inspect evidence behind matches and misses.
- Review eight selected ATT&CK techniques, rerun saved tests and export PDF, CSV or JSON.

## Try it

Follow the installation steps in README.md, then use the ten-event exercise in docs/USER_GUIDE.md. Expect three true positives, one false positive and six true negatives.

## Verification and limits

Local Windows verification covered 85 backend cases, five frontend tests and one Edge workflow across ten pages. See docs/TESTING.md for scope. Synthetic scores do not establish production performance. Docker and clean cross-platform installs remain unverified.

Keep the unauthenticated application on loopback and use only synthetic records. The dependency audit reported PYSEC-2026-2447 in diskcache 5.6.3 through pySigma, with no fixed version listed. See SECURITY.md for exposure and precautions.
