FROM python:3.13.18-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
COPY booknook booknook
USER nobody
EXPOSE 8080
CMD ["uvicorn", "booknook.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
