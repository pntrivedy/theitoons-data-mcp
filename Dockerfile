FROM python:3.12-slim
WORKDIR /app
COPY --chmod=644 server.py tools.json ./
ENV MCP_TRANSPORT=http MCP_PORT=8090 PYTHONUNBUFFERED=1
EXPOSE 8090
USER nobody
CMD ["python3", "server.py", "--http"]
