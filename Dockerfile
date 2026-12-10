FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/* && useradd -m orbit
WORKDIR /app
COPY orbit.py sources.json ./
COPY web web
RUN mkdir data && chown orbit data
USER orbit
EXPOSE 8080
CMD ["python","orbit.py"]
