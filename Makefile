# Run everything with one command (used inside the job container too).
.PHONY: up run bench test down

up:            ## start the cluster
	docker compose up -d --build

run:           ## serial + distributed + correctness on the sample
	docker compose exec -T job bash run.sh

test:          ## correctness check only (prints PASS/FAIL)
	docker compose exec -T job python3 tests/test_correctness.py

bench:         ## 1,2,4 workers x 3 runs -> benchmarks/results.csv + docs/speedup.png
	docker compose exec -T job bash benchmarks/run_benchmarks.sh

down:          ## stop everything
	docker compose down
