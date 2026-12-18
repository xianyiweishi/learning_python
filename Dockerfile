FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# tensorflow の INFO / WARNING ログを抑える
ENV TF_CPP_MIN_LOG_LEVEL=2
# matplotlib は画面なしで使う (画像ファイルへの保存のみ)
ENV MPLBACKEND=Agg

WORKDIR /app

RUN apt-get update && apt-get install -y \
    default-libmysqlclient-dev \
    build-essential \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x entrypoint.sh

ENTRYPOINT ["./entrypoint.sh"]
CMD ["sleep", "infinity"]
