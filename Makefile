PYTHON ?= python
.PHONY: app test reproduce reproduce-fast smoke-live
app:
	$(PYTHON) -m app.app
test:
	$(PYTHON) -m eval.dev_tests
reproduce:
	$(PYTHON) -m eval.reproduce
reproduce-fast:
	$(PYTHON) -m eval.reproduce --fast
smoke-live:
	py -3.11 -m src.llm.smoke_live
