"""Agent tools, grouped by workflow step."""
from wbt_agent.tools.content_tools import analyze_content, check_video_abcd, content_presentation
from wbt_agent.tools.discovery_tools import instagram_radar, prospect_update, youtube_radar
from wbt_agent.tools.brief import extract_brief, refine_brief, save_step_notes, update_brief, workflow_status
from wbt_agent.tools.graph_tools import (
    audit_brand,
    build_influence_map,
    check_exclusivity,
    match_talents,
    set_shortlist,
    talent_profile,
)
from wbt_agent.tools.feedback_tools import brand_feedback, confirm_feedback, extract_brand_feedback
from wbt_agent.tools.insight_tools import agency_benchmark, audience_quality, campaign_effectiveness, discover_talents
from wbt_agent.tools.report_tools import export_report, open_dossier
from wbt_agent.tools.forecast_tools import forecast_campaign
from wbt_agent.tools.plan_tools import campaign_report, export_deliverable, log_result, save_campaign_plan, save_strategy

WORKFLOW_TOOLS = [
    workflow_status,
    refine_brief,
    extract_brief,
    update_brief,
    audit_brand,
    agency_benchmark,
    build_influence_map,
    match_talents,
    check_exclusivity,
    talent_profile,
    discover_talents,
    audience_quality,
    youtube_radar,
    instagram_radar,
    prospect_update,
    analyze_content,
    check_video_abcd,
    content_presentation,
    set_shortlist,
    save_strategy,
    save_campaign_plan,
    forecast_campaign,
    campaign_report,
    campaign_effectiveness,
    log_result,
    extract_brand_feedback,
    confirm_feedback,
    brand_feedback,
    save_step_notes,
    export_deliverable,
    export_report,
    open_dossier,
]
