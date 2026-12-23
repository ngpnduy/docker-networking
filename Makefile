PYTHON ?= python3
MODE ?= direct
RUN ?= r1
DURATION ?= 360
INPUT ?= results

.PHONY: help test validate build demo sample swarm up-a up-b down-a down-b check benchmark compare monitor-up monitor-stop load delay-on delay-off

help:
	@echo 'Local:     make test | validate | demo | sample'
	@echo 'Two hosts: make up-b, then make up-a and make check'
	@echo 'Modes:     MODE=direct (default), overlay, encrypted'
	@echo 'Measure:   make benchmark RUN=r1 | compare INPUT=results'
	@echo 'Observe:   make monitor-up | load | delay-on | delay-off | monitor-stop'
	@echo 'Cleanup:   make down-a, then make down-b'

test:
	$(PYTHON) -m unittest discover -s tests -v

validate:
	@for file in scripts/*.sh; do bash -n "$$file" || exit 1; done
	$(PYTHON) tests/validate_compose.py

build:
	docker build -t docker-networking-lab:local app

demo: build
	bash scripts/demo.sh

sample:
	$(PYTHON) scripts/compare_modes.py benchmarks/performance

swarm:
	bash scripts/swarm-init.sh

up-a up-b:
	bash scripts/lab.sh $(lastword $(subst -, ,$@))-up "$(MODE)"

down-a down-b:
	bash scripts/lab.sh $(lastword $(subst -, ,$@))-down "$(MODE)"

check monitor-up monitor-stop delay-on delay-off:
	bash scripts/lab.sh $@ "$(MODE)"

benchmark:
	bash scripts/benchmark.sh "$(MODE)" "$(RUN)"

compare:
	$(PYTHON) scripts/compare_modes.py "$(INPUT)"

load:
	bash scripts/monitor-load.sh "$(MODE)" "$(DURATION)"
