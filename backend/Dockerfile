FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p instance

ENV PORT=5000
EXPOSE 5000

# Run migrations/seed manually the first time via `docker exec -it <container> python seed.py`
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "run:app"]
