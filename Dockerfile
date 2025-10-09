FROM python:3.10.1

# Set the timezone to IST
RUN ln -sf /usr/share/zoneinfo/Asia/Kolkata /etc/localtime

RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

COPY requirements.txt .

RUN pip install -r requirements.txt

COPY . /app

ADD . .

# RUN python3 manage.py makemigrations

# RUN python3 manage.py migrate

# CMD ["python3", "manage.py", "runserver", "0.0.0.0:8000"]
