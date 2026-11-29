.DEFAULT_GOAL := test
PYTHON ?= python3
MVN ?= mvn
ACTIONLINT ?= actionlint

.PHONY: test static unit integration preflight

test:
	$(MAKE) static
	$(MAKE) unit
	$(MAKE) integration

static:
	$(ACTIONLINT) -shellcheck='' .github/workflows/*.yml
	$(PYTHON) scripts/check_local.py source

unit:
	$(PYTHON) -m unittest discover -s tests -v

preflight:
	$(PYTHON) -c 'import sys; assert sys.version_info >= (3,12), "Python 3.12+ required"'
	$(MVN) --version | $(PYTHON) -c 'import sys; s=sys.stdin.read(); print(s); assert "Apache Maven 3.8.7" in s and "Java version: 17" in s, "Maven 3.8.7 and Java 17 required"'

integration: preflight
	$(MVN) -B -f demo-parent/pom.xml clean install -DskipTests=true
	$(MVN) -B clean deploy -e -U -DskipTests=true
	$(PYTHON) scripts/check_local.py delivery --tests false
	$(MVN) -B clean deploy -e -U -DskipTests=false
	$(PYTHON) scripts/check_local.py delivery --tests true
