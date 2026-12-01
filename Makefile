.PHONY: backend

backend:
	cd backend && uv run python src/lychd/app.py
