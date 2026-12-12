FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY research_job/requirements.txt .
RUN pip install -r requirements.txt
# Only what the research needs: code, prompt, campaign list, MMB awards, the graph (for known IDs)
COPY services/__init__.py services/campaign_research_service.py services/kg_postprocess.py services/youtube_check.py services/
COPY prompts/ prompts/
COPY data_campaigns/campaigns.csv data_campaigns/mmb_2026_awards.csv data_campaigns/
COPY graph/data/wbt/kg_bq/kg_graph.json graph/data/wbt/kg_bq/
COPY graph/data/wbt/wbt_talent_social.csv graph/data/wbt/
COPY research_job/main.py .
RUN chown -R nobody /app
USER nobody
ENTRYPOINT ["python", "main.py"]
