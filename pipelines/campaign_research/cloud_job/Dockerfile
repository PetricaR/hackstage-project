FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PYTHONPATH=/app/src
WORKDIR /app
COPY cloud_job/requirements.txt .
RUN pip install -r requirements.txt
# Only what the research needs: code, prompt, campaign list, MMB awards, the graph (for known IDs)
COPY src/services/__init__.py src/services/paths.py src/services/campaign_research_service.py src/services/kg_postprocess.py src/services/youtube_check.py src/services/
COPY prompts/ prompts/
COPY data/campaigns/campaigns.csv data/campaigns/mmb_2026_awards.csv data/campaigns/
COPY data/graph_old/wbt/kg_bq/kg_graph.json data/graph_old/wbt/kg_bq/
COPY data/graph_old/wbt/wbt_talent_social.csv data/graph_old/wbt/
COPY cloud_job/main.py .
RUN chown -R nobody /app
USER nobody
ENTRYPOINT ["python", "main.py"]
