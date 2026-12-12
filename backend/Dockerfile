FROM python:3.12-slim
WORKDIR /app
ARG WITH_REMBG=false
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
 && if [ "$WITH_REMBG" = "true" ]; then pip install --no-cache-dir -r requirements-rembg.txt; fi
COPY app ./app
# Run as an unprivileged user, not root
RUN useradd --system --uid 10001 --home-dir /app wardrobe \
 && mkdir -p /data && chown wardrobe /data
USER wardrobe
ENV WARDROBE_DATA=/data
VOLUME ["/data"]
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
