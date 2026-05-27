FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY discord_rent ./discord_rent
ENV DB_PATH=/data/rentals.db
CMD ["python", "-m", "discord_rent.main"]
