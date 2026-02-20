.PHONY: evals test fmt lint clean

# Runs the default eval suite configured in `evals.toml`.
evals:
	python3 tools/run_evals.py

test:
	python3 -m unittest discover -s tests -p 'test_*.py' -q

fmt:
	cargo fmt --all

lint:
	cargo clippy --all-targets --all-features -- -D warnings

clean:
	rm -rf .tmp results
