export PYTHONDONTWRITEBYTECODE := 1
PYTHON ?= python3
BUILD ?= build/reviewer
DRY_RUN ?=
ARCHIVE ?=
REVIEWER = $(PYTHON) -m repro.reviewer
ARGS = --build "$(BUILD)" $(DRY_RUN)

.PHONY: setup data reproduce reproduce-all verify figure-1 figure-2 figure-3 figure-4 supplementary tables train-srn inspect export-archived public-candidate test
setup:
	$(REVIEWER) setup $(ARGS)
data:
	$(REVIEWER) data $(ARGS) $(if $(ARCHIVE),--archive "$(ARCHIVE)",)
reproduce:
	$(REVIEWER) reproduce $(ARGS)
reproduce-all:
	$(REVIEWER) reproduce-all $(ARGS)
verify:
	$(REVIEWER) verify $(ARGS)
figure-1 figure-2 figure-3 figure-4 supplementary tables train-srn:
	$(REVIEWER) $@ $(ARGS)
inspect:
	$(REVIEWER) inspect $(ARGS)
export-archived:
	$(REVIEWER) export-archived $(ARGS)
public-candidate:
	$(REVIEWER) public-candidate $(ARGS)
test:
	MPLCONFIGDIR="$(abspath $(BUILD))/.matplotlib" MPLBACKEND=Agg $(PYTHON) -m unittest discover -s tests -v
