# Mule Demo POC

This example rehearses a MuleSoft delivery pattern: **DEV builds and publishes an application JAR, deploys it to DEV, then separate manual runs select that publication for SIT, UAT or PROD without rebuilding it.** All application code, catalogue data, coordinates and parent configuration are synthetic.

This repository is a standalone Mule application and migration demonstration with its own reusable workflows, synthetic data and Jenkins examples.

## Architecture

```text
                         MULE DEMO - PRODUCT CATALOGUE
                         =============================

     Developer
          |
          | push to main OR manual dispatch
          | inputs: version, execute_munit, require_secret
          v
  +-------------------------------------------------------------+
  | 01-build-publish-dev.yml                                    |
  | Thin caller: orchestrates reusable workflows with job needs |
  +-----------------------------+-------------------------------+
                                |
                                v
  +-------------------------------------------------------------+
  | reusable-mule-build.yml                                     |
  |                                                             |
  | Checkout -> Java 17 + Maven -> Python tests -> parent POM   |
  |                                    |                        |
  |                                    v                        |
  |                         mvn clean deploy                    |
  |                     optional real MUnit tests               |
  |                                    |                        |
  |                                    v                        |
  |                  product catalogue Mule JAR + POM           |
  |                  GAV, source revision, SHA-256              |
  +-----------------------------+-------------------------------+
                                |
                                v
  +-------------------------------------------------------------+
  | Local folder: demo-exchange/                                |
  | Stands in for Anypoint Exchange; no Anypoint API calls      |
  | Folder saved as a GitHub Actions artifact (7 days)          |
  +-----------------------------+-------------------------------+
                                |
              SAME published JAR + POM, NO rebuild
                                v
             +------------------+-------------------+
             |                                      |
             v                                      v
  +----------------------------+     +-----------------------------+
  | Automatic DEV deployment   |     | 02-deployment-only.yml      |
  | DEV only; then stop        |     | Manual: prior run + version |
  | Same reusable deployer     |     | + destination environment   |
  +----------+-----------------+     +--------------+--------------+
             |                                      |
             +------------------+-------------------+
                                v
  +-------------------------------------------------------------+
  | reusable-mule-deploy.yml                                    |
  |                                                             |
  | Download publication -> verify GAV/run/JAR/POM checksums    |
  |                                |                            |
  |                                v                            |
  | DEMO_TOKEN -----------------> check secret presence         |
  | (inert Actions secret;        value never logged            |
  |  passed explicitly)            |                            |
  |                                v                            |
  | Read catalogue.json from JAR -> localhost Python stand-in   |
  |                                |                            |
  |       /health + /catalogue?category=electronics             |
  |               + unknown-category HTTP checks                |
  |                                |                            |
  |                                v                            |
  |      JSON receipt: artifact identity, checksum, no rebuild  |
  +-------------------------------------------------------------+

  SIT, UAT and PROD each require a separate manual run.

  Real: Maven packaging/publication, optional MUnit in Mule Kernel,
        artifact selection, byte verification and HTTP smoke checks.
  Simulated: Exchange and CloudHub deployment. No external deployment.

  LOCAL EQUIVALENT: make
    lint + XML/link checks + Python tests
      -> Maven skip-tests publication + four-environment checks
      -> Maven MUnit publication + four-environment checks
      -> repeat UAT selection without rebuilding
```

## What runs for real, and what is simulated

| Part | Implementation |
|---|---|
| Application source | A real Mule XML HTTP flow with two synthetic catalogue entries, plus a synthetic parent POM |
| Toolchain | Java 17, checksum-verified Maven 3.8.7, Mule Maven plugin 4.3.1, Mule runtime selector 4.9.0 and MUnit 3.4.0 |
| Packaging and Maven publication | Real `mvn clean deploy -e -U -DskipTests=true`, producing a Mule application JAR and publishing it and its POM into the local `demo-exchange/` folder |
| Anypoint Exchange stand-in | A local folder named `demo-exchange/` stores the published JAR and POM in Maven repository layout. GitHub Actions saves this folder as a workflow artifact for seven days. Deployment jobs download it to select the same published JAR; no Anypoint Exchange service is contacted |
| Artifact selection | Real verification of group/artifact/version, publication run, source repository and SHA-256 of the published JAR and POM |
| CloudHub deployment | Simulated; no CloudHub API is called and no Mule runtime is started by the deployment jobs |
| Deployment smoke checks | Real HTTP requests to a temporary localhost-only Python service, using catalogue data read from the selected JAR. This is explicitly not Mule execution |
| MUnit | Three real MUnit definitions are supplied. Delivery skips them by default; optional execution is a separate mode, and must produce three executed-test records to be reported as successful |
| Secrets | Uses the example repository's inert `DEMO_TOKEN` to demonstrate explicit secret passing and missing-secret failure. It authenticates to no real service |

**A green default run proves packaging, publication, selection, byte preservation and the simulated delivery path. It does not prove Mule runtime behaviour, MUnit execution, Exchange publication or CloudHub deployment.**

## Validation

Run `make` to perform the local checks described below.

## Run the main demo

1. Open **Actions → 01 Mule Demo build, publish and deploy to DEV → Run workflow** on `main`.
2. Enter a version such as `1.0.0`.
3. Leave **execute_munit** unchecked to preserve the delivery path's test-skipping behaviour.
4. Leave **require_secret** checked. Use the inert repository `DEMO_TOKEN`; it grants access to no external service.
5. Open **DEV build and publication**: inspect the Maven command and uploaded `mule-exchange-<run-id>` artifact.
6. Open **DEV deployment** to inspect selection, checksum verification, three HTTP checks and its saved receipt. The workflow stops after DEV; it does not start SIT, UAT or PROD.
7. To deploy higher, follow the manual deployment instructions below. Compare that receipt with DEV: `jar_sha256`, `source_commit` and `source_run_id` should match, and `rebuilt` is `false`.

PROD is just a label in a local simulator. These jobs do not create GitHub Environments or configure production approvals. Each simulator is destroyed at the end of its job.

## Demo secret

The simulated deployment uses an inert `DEMO_TOKEN` to demonstrate secret passing. It is a dummy value with no external permissions. To configure or replace it, use the hidden prompt:

```bash
gh secret set DEMO_TOKEN --repo alex-harvey-z3q/mule-demo
```

The value was supplied privately and grants no access to any external service. Successful deployment runs have already verified secret passing with **require_secret** enabled. No further secret setup is needed to run this demo.

The workflows pass the secret explicitly to the reusable deployer. A run with **require_secret** selected fails if the value is missing. No token value is logged or written to a receipt. The existing secret can be replaced using the command above or managed through Settings → Secrets and variables → Actions.

## Manually deploy SIT, UAT or PROD

Each invocation deploys to one destination only. Run it separately for each required environment. There is no automatic chain, enforced ordering or approval gate between these manual runs.

1. Copy the numeric run ID and the exact published version from a successful workflow 01 run.
2. Open **02 Mule Demo deploy an existing publication → Run workflow**.
3. Enter that run ID and version, choose SIT/UAT/PROD, and run it.
4. There is **no build job, Maven installation or packaging command**. It downloads the saved repository snapshot and selects the requested publication.
5. Try a different version: selection must fail instead of silently rebuilding or choosing another package.

```bash
gh workflow run 01-build-publish-dev.yml \
  --repo alex-harvey-z3q/mule-demo --ref main \
  -f version=1.0.0 -f execute_munit=false -f require_secret=true

# Replace RUN_ID with the successful publication run's numeric ID.
gh workflow run 02-deployment-only.yml \
  --repo alex-harvey-z3q/mule-demo --ref main \
  -f source_run_id=RUN_ID -f version=1.0.0 \
  -f target_environment=UAT -f require_secret=true
```

GitHub artifacts are a demonstration transport, not a persistent Exchange replacement. After seven days the publication may expire. Different publication runs have separate namespaces: the **run ID plus coordinates plus digest** identifies the selected package here. The POC does not enforce global immutability of a version across separate runs.

## Demonstrated delivery pattern

| Stage | Maven/platform behaviour being represented | POC behaviour |
|---|---|---|
| DEV build and publish | `mvn clean deploy -e -U -DskipTests=true` | Same Maven lifecycle/skip flags; publishes into the local `demo-exchange/` folder, which stands in for Anypoint Exchange |
| DEV deployment after successful build | `mvn mule:deploy -DskipTests=true` with environment-specific settings | Reusable deployment-only workflow selects the published JAR and runs the simulator |
| SIT/UAT/PROD deployment | `mvn mule:deploy -DskipTests=true` selecting an Exchange asset | Same selector/byte-verification path; no rebuild and no new Maven publication |

The `mule:deploy` goal is **not executed** against a pretend CloudHub endpoint. Replacing the simulated adapter with real Exchange and CloudHub access is a distinct later integration task requiring an authorised personal sandbox or approved enterprise environment.

The synthetic parent POM centralises the demo toolchain versions and is installed before the application build. All dependencies come from public Maven/MuleSoft repositories.

## Three synthetic MUnit cases

The suite in [src/test/munit/catalogue-test.xml](src/test/munit/catalogue-test.xml) checks:

1. Electronics selects the expected packaged product.
2. Home uses a mocked data-loading boundary.
3. An unknown category produces an empty result.

The optional `execute_munit` input changes Maven's test-skip flag to `false` and enables the declared 80% coverage gate for the application logic. The HTTP adapter flow is explicitly excluded from this MUnit coverage calculation; the synthetic tests call the logic flow directly. The manifest requires evidence of exactly three executed, non-failing tests. It cannot turn a skipped run into an apparent MUnit success.

The POM selects the **Mule Kernel** runtime. The selected test combination is Mule CE 4.9.0 and MUnit 3.4.0; the workflow requires three executed tests with no failures or errors before recording test-enabled publication as successful. The HTTP adapter flow is excluded from the declared coverage calculation. Public runtime availability remains a dependency; a future resolution or test failure stops the build rather than producing a simulated pass. Enterprise runtime tests can require vendor credentials and are outside this credential-free example.

MUnit starts a real Mule Kernel runtime in the **build job** when requested. The receipt field `mule_runtime_executed: false` describes the **deployment job**, which always uses the Python stand-in.

## Files of interest

| File | Purpose |
|---|---|
| [pom.xml](pom.xml) | Mule packaging, file repository and MUnit execution/coverage configuration |
| [demo-parent/pom.xml](demo-parent/pom.xml) | Synthetic shared versions and public repositories |
| [src/main/mule/catalogue.xml](src/main/mule/catalogue.xml) | HTTP listener, flow references, resource loading and filtering |
| [.github/workflows/01-build-publish-dev.yml](.github/workflows/01-build-publish-dev.yml) | Build/publication caller followed by DEV deployment only |
| [.github/workflows/reusable-mule-build.yml](.github/workflows/reusable-mule-build.yml) | Reusable build/publication workflow |
| [.github/workflows/reusable-mule-deploy.yml](.github/workflows/reusable-mule-deploy.yml) | Reusable deployment-only workflow |
| [.github/workflows/02-deployment-only.yml](.github/workflows/02-deployment-only.yml) | Manual promotion from an existing publication run |
| [scripts/platform.py](scripts/platform.py) | Selector/checksum verification, local runtime stand-in, smoke checks and receipts |
| [tests/test_platform.py](tests/test_platform.py) | Simulator/selection tests, separate from MUnit |
| [jenkins](jenkins) | Synthetic Jenkins shell equivalents, not exports from a live server |

## Local use

Install Java 17, Maven 3.8.7, Python 3.12 or newer and [actionlint](https://github.com/rhysd/actionlint). Then run:

```bash
make
```

The default target runs workflow linting, XML parsing, documentation-link checks, seven Python tests, real Maven packaging/publication in both test-skipping and MUnit-enabled modes, and simulated DEV/SIT/UAT/PROD deployment. It checks the MUnit results, packaged content and matching artifact checksums, then repeats UAT selection from the saved publication without rebuilding. This local test harness automatically exercises every destination to validate the deployer; the GitHub workflows require separate manual runs for higher environments.

The integration checks download public Maven dependencies and start localhost HTTP servers. Outputs go to ignored `target/`, `demo-exchange/` and `receipts/` directories. They use an inert local demo token, with no external service credentials. Maven's `clean` goal replaces previous build output.

```bash
make unit                 # Python tests only
make static               # Lint and source checks only
make integration          # Both Maven modes and simulated delivery
make PYTHON=python3.12 MVN=/path/to/mvn ACTIONLINT=/path/to/actionlint
```

Local simulator tests use a tiny ZIP fixture to exercise selection and HTTP handling. **That fixture is not used by the build workflow**, which requires the real Maven-published Mule application JAR.

## Design improvements deliberately made visible

- The DEV deployment waits for successful publication. Higher-environment deployment is triggered separately by a person.
- Deployment-only jobs verify the selected JAR/POM bytes before use.
- Each environment records the same artifact identity and whether tests actually ran.
- Secret values are absent from logs, summaries and receipts.
- All network deployment calls are confined to loopback; no application deployment reaches external systems.
- The test-skipping delivery baseline is distinct from optional test execution.

## Primary documentation

- [MuleSoft: MUnit Maven plugin, skip flags and runtime selection](https://docs.mulesoft.com/munit/latest/munit-maven-plugin)
- [MuleSoft: CloudHub 2 deployment through Maven](https://docs.mulesoft.com/mule-runtime/latest/deploy-to-cloudhub-2)
- [MuleSoft: publishing assets through Maven](https://docs.mulesoft.com/exchange/to-publish-assets-maven)
- [GitHub: reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)
