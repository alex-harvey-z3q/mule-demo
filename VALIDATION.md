# Validation

Validated on 29 November 2026 against commit `0f416972a2e9c68c56b80352f65fa3d69995de93`.

| Check | Result |
|---|---|
| Workflow syntax (actionlint) | Passed for all four workflow files |
| Python selector and simulator tests | Seven passed |
| XML definitions | All parsed successfully |
| [Default build and promotion](https://github.com/alex-harvey-z3q/mule-demo/actions/runs/46208479253) | Passed; default test-skipping mode and all four simulated environments |
| [Build with real MUnit tests](https://github.com/alex-harvey-z3q/mule-demo/actions/runs/46208476100) | Passed; version 1.1.0, three executed tests, DEV → SIT → UAT → PROD |
| [Manual deployment-only run](https://github.com/alex-harvey-z3q/mule-demo/actions/runs/46208760302) | Passed; UAT selected version 1.1.0 from publication run 46208476100 without a build job |

The four downloaded environment receipts from the test-enabled run have identical source run, source revision, JAR checksum and POM checksum. Each records `rebuilt: false`, three HTTP smoke checks and secret presence without its value.

Published JAR SHA-256:

```text
4f60fdf2c54e60b9cdb38d347c31daaf99d26323b83a2412ff93d07d4102d8ce
```

Published POM SHA-256:

```text
e68790ef0c3b8beb5d3029f657f2baecdd41a9c6ccd21059efc83fc3519fe63b
```

MUnit executes the real Mule Kernel in the build job when selected. Deployment remains a localhost Python simulation using data from the published Mule JAR. No real Exchange publication or CloudHub deployment is claimed.

This repository has a fresh root commit, its own workflows and demo secret, and a single remote: `https://github.com/alex-harvey-z3q/mule-demo.git`.
