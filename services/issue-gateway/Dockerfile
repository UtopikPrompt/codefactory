FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
WORKDIR /app
COPY app.py /app/app.py
RUN useradd --create-home --uid 10001 codefactory
USER 10001
EXPOSE 8080
ENTRYPOINT ["python", "/app/app.py"]
