FROM python:3.12-slim
WORKDIR /srv
RUN mkdir -p /data && chown 10001:10001 /data
COPY app/ ./app/
USER 10001:10001
VOLUME ["/data"]
EXPOSE 8080
CMD ["python", "-B", "-u", "-m", "app.main"]
