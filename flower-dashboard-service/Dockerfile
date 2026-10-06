FROM python:3.12-slim

WORKDIR /app

# Copy requirements
COPY requirements.txt /app/requirements.txt

# Install dependencies
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy customized Flower source
COPY flower /app/flower

# Install customized Flower
RUN pip install --no-cache-dir /app/flower

# Copy standalone Flower configuration
COPY flowerconfig.py /app/flowerconfig.py

EXPOSE 5555

CMD ["celery", "flower", "--port=5555"]