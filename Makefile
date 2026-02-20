.PHONY: evals test clean

# Runs the default eval suite configured in `evals.toml`.
evals:
	python3 tools/run_evals.py

test:
	python3 -m unittest discover -s tests -p 'test_*.py' -q

clean:
	rm -rf .tmp results
