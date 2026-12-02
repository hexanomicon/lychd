.PHONY: setup start stop status test

setup:  ## download llama.cpp, models and the database image into ~/.lychd
	cd backend && uv run lychd setup

start:  ## start everything; Ctrl-C stops it
	cd backend && uv run lychd start

stop:
	cd backend && uv run lychd stop

status:
	cd backend && uv run lychd status

test:
	cd backend && uv run pytest
