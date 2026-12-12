"""Agent tools, grouped by workflow step."""
from wbt_agent.tools.brief import extract_brief, refine_brief, save_step_notes, update_brief, workflow_status
from wbt_agent.tools.graph_tools import (
    audit_brand,
    build_influence_map,
    check_exclusivity,
    match_talents,
    set_shortlist,
    talent_profile,
)
from wbt_agent.tools.plan_tools import campaign_report, export_deliverable, log_result, save_campaign_plan, save_strategy

WORKFLOW_TOOLS = [
    workflow_status,
    refine_brief,
    extract_brief,
    update_brief,
    audit_brand,
    build_influence_map,
    match_talents,
    check_exclusivity,
    talent_profile,
    set_shortlist,
    save_strategy,
    save_campaign_plan,
    campaign_report,
    log_result,
    save_step_notes,
    export_deliverable,
]
