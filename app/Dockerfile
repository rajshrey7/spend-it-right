FROM python:3.11-slim
ENV PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PORT=7860
WORKDIR /campaign
RUN useradd -m -u 1000 studio && mkdir work && chown studio work
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY config/ config/
COPY src/ src/
COPY snapshot/ snapshot/
USER studio
EXPOSE 7860
CMD ["python", "-m", "app.app"]
