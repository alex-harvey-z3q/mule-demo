# Validation

Validated on 29 November 2026 against application commit `9a08784`.

| Check | Result |
|---|---|
| Workflow syntax | All four workflow files pass actionlint |
| Python simulator and artifact selection | Seven tests pass |
| XML definitions | All parse successfully |
| [Catalogue build and promotion, version 2.0.0](https://github.com/alex-harvey-z3q/mule-demo/actions/runs/46210468198) | Passed; three real MUnit tests, zero failures, errors or skips |
| Simulated DEV → SIT → UAT → PROD delivery | All four passed; identical JAR checksums, no rebuilds |
| Built application contents | Published POM, embedded POM, catalogue resource and application XML checked |

MUnit runs the real Mule Kernel in the build job. Deployment uses a temporary localhost Python service with product data read from the published Mule JAR. No real Exchange publication or CloudHub deployment is claimed.

Published JAR SHA-256:

```text
c7fa8e091df992e4ecbb1dc51b5e01ccc91c45594e108856fe939633d03f0a70
```
