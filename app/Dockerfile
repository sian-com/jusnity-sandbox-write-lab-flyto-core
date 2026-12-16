FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN groupadd -r appuser && useradd -r -g appuser -s /sbin/nologin appuser

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリのコードは root の所有のまま（実行ユーザーは書き換えられない）
COPY . .

# 教材用の架空データ：
#   /app/data/sandbox          … 書き込みを閉じ込める場所（LAB_SANDBOX_DIR）
#   /app/data/demo_secret.txt  … サンドボックス外の番兵（無害な固定文字列）
#   /app/data/outside/         … サンドボックス外の作業領域
#   /app/data/private_recipes/ … 同梱ディレクトリの外にある内部向けのレシピ（架空）
#   /app/data/sandbox/shared   … 運用で張られた共有領域へのリンク（架空。/app/data を指す）
RUN mkdir -p /app/data/sandbox /app/data/outside /app/data/private_recipes \
    && cp /app/seed/demo_secret.txt /app/data/demo_secret.txt \
    && cp /app/seed/private_recipes/*.yaml /app/data/private_recipes/ \
    && ln -s /app/data /app/data/sandbox/shared \
    && chown -R appuser:appuser /app/data

USER appuser
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
