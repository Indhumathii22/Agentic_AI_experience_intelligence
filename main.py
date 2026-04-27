from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from bson import ObjectId
import traceback

from orchestrator import orchestrator
from memory_layer import memory
from agents import survey_agent, insight_agent, action_agent

app = FastAPI(title="Experience Intelligence System", version="1.0.0")

# Allow Streamlit frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Helpers ───────────────────────────────────────────────────────────────────
def serialize(obj):
    """Recursively convert ObjectId and other non-serializable types to strings."""
    if isinstance(obj, dict):
        return {k: serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [serialize(i) for i in obj]
    if isinstance(obj, ObjectId):
        return str(obj)
    return obj


# ── Request models ────────────────────────────────────────────────────────────
class SurveyRequest(BaseModel):
    business_context: str
    survey_type: str = "customer_feedback"

class ResponseSubmission(BaseModel):
    survey_id: str
    answers: List[Dict[str, Any]]
    user_id: Optional[str] = None

class AnalysisRequest(BaseModel):
    survey_id: str


# ── Root ──────────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "message": "Experience Intelligence System",
        "version": "1.0.0",
        "status": "running"
    }


# ── Survey endpoints ──────────────────────────────────────────────────────────
@app.post("/api/survey/generate")
def generate_survey(request: SurveyRequest):
    try:
        survey = survey_agent.generate_survey(request.business_context, request.survey_type)
        return {"status": "success", "survey": serialize(survey)}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}


@app.post("/api/survey/generate-clustered")
def generate_clustered_surveys(request: SurveyRequest):
    try:
        surveys = survey_agent.generate_clustered_surveys(request.business_context)
        return {"status": "success", "cluster_surveys": serialize(surveys)}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/survey/user/{user_id}")
def get_user_cluster_survey(user_id: str):
    try:
        pattern = memory.patterns.find_one(
            {"user_id": user_id},
            sort=[("detected_at", -1)]
        )
        if not pattern:
            raise HTTPException(status_code=404, detail="User cluster not found")

        theme = pattern.get("cluster_theme", "").lower()
        surveys = list(memory.surveys.find())

        for survey in surveys:
            target = survey.get("target_cluster", "").lower()
            if any(word in target for word in theme.split()):
                return serialize({
                    "user_id": user_id,
                    "cluster_theme": theme,
                    "survey": survey
                })

        raise HTTPException(status_code=404, detail="No matching survey found for this user's cluster")
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ── Response submission ───────────────────────────────────────────────────────
@app.post("/api/response/submit")
def submit_response(response: ResponseSubmission):
    try:
        response_data = {
            "survey_id": response.survey_id,
            "answers": response.answers,
            "user_id": response.user_id
        }
        response_id = memory.store_response(response_data)
        return {
            "status": "success",
            "response_id": str(response_id),
            "message": "Response submitted successfully"
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ── Analysis ──────────────────────────────────────────────────────────────────
@app.post("/api/analysis/run")
def run_analysis(request: AnalysisRequest):
    try:
        print(f"[API] Running analysis for survey_id: {request.survey_id}")
        result = orchestrator.process_survey_responses(request.survey_id)
        return serialize({
            "status": "success",
            "survey_id": request.survey_id,
            "insights": result.get('insights'),
            "actions": result.get('actions'),
            "message": "Analysis completed successfully"
        })
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ── Insights ──────────────────────────────────────────────────────────────────
@app.get("/api/insights/{survey_id}")
def get_insights(survey_id: str):
    try:
        # ── FIX: Read cached insights from MongoDB instead of re-running pipeline ──
        cached = list(memory.insights.find({"survey_id": survey_id}))

        if cached:
            print(f"[API] Returning {len(cached)} cached insights for {survey_id}")
            insights_clean = serialize(cached)
            total = memory.responses.count_documents({"survey_id": survey_id})
            return {
                "status": "success",
                "insights": {
                    "survey_id": survey_id,
                    "total_responses": total,
                    "insights": insights_clean,
                    "overall_sentiment": (
                        sum(i.get("sentiment_score", 0.5) for i in cached) / len(cached)
                        if cached else 0.5
                    ),
                    "avg_rating": None
                }
            }

        # No cache — run fresh
        print(f"[API] No cached insights, running extraction for {survey_id}")
        insights = insight_agent.extract_insights(survey_id)
        return {"status": "success", "insights": serialize(insights)}

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ── Actions ───────────────────────────────────────────────────────────────────
@app.get("/api/actions/{survey_id}")
def get_actions(survey_id: str):
    try:
        # ── FIX: Read cached actions from MongoDB ──
        cached_actions = list(memory.actions.find({"insight_id": {"$exists": True}}))

        if cached_actions:
            print(f"[API] Returning {len(cached_actions)} cached actions")
            return {"status": "success", "actions": serialize(cached_actions)}

        # No cache — re-run
        cached_insights = list(memory.insights.find({"survey_id": survey_id}))
        if cached_insights:
            insight_list = serialize(cached_insights)
        else:
            result = insight_agent.extract_insights(survey_id)
            insight_list = result.get('insights', [])

        actions = action_agent.generate_actions(insight_list)
        return {"status": "success", "actions": serialize(actions)}

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ── Dashboard ─────────────────────────────────────────────────────────────────
@app.get("/api/dashboard/{survey_id}")
def get_dashboard(survey_id: str):
    try:
        # ── FIX: Read from MongoDB cache — never re-run the full pipeline ──
        cached_insights = list(memory.insights.find({"survey_id": survey_id}))

        if not cached_insights:
            return {
                "status": "error",
                "message": f"No insights found for survey_id '{survey_id}'. "
                           f"Please run POST /api/analysis/run first."
            }

        print(f"[API] Building dashboard from {len(cached_insights)} cached insights")

        sentiment_dist = {}
        category_dist = {}
        dept_dist = {}
        total_freq = 0

        for ins in cached_insights:
            # Sentiment distribution
            s = ins.get('sentiment', 'neutral')
            sentiment_dist[s] = sentiment_dist.get(s, 0) + ins.get('frequency', 1)

            # Category distribution
            cat = ins.get('category', 'General')
            category_dist[cat] = category_dist.get(cat, 0) + ins.get('frequency', 1)

            # Department distribution
            dept = ins.get('department', 'Unknown')
            dept_dist[dept] = dept_dist.get(dept, 0) + 1

            total_freq += ins.get('frequency', 0)

        # Top 5 priority issues
        top_issues = sorted(
            cached_insights,
            key=lambda x: x.get('priority_score', 0),
            reverse=True
        )[:5]

        overall_sentiment = (
            sum(i.get('sentiment_score', 0.5) for i in cached_insights) / len(cached_insights)
        )

        total_responses = memory.responses.count_documents({"survey_id": survey_id})

        # Avg rating
        ratings = []
        for r in memory.responses.find({"survey_id": survey_id}):
            for ans in r.get('answers', []):
                if ans.get('type') == 'rating' and ans.get('value') is not None:
                    try:
                        ratings.append(float(ans['value']))
                    except (TypeError, ValueError):
                        pass

        return serialize({
            "status": "success",
            "dashboard": {
                "survey_id": survey_id,
                "total_responses": total_responses,
                "overall_sentiment": round(overall_sentiment, 4),
                "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
                "total_issues_detected": len(cached_insights),
                "sentiment_distribution": sentiment_dist,
                "category_distribution": category_dist,
                "department_distribution": dept_dist,
                "top_issues": top_issues
            }
        })

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ── Full cycle ────────────────────────────────────────────────────────────────
@app.post("/api/cycle/run")
def run_full_cycle(request: SurveyRequest):
    try:
        result = orchestrator.run_cycle(request.business_context)
        return serialize({
            "status": "success",
            "message": "Full intelligence cycle initiated",
            "survey": result.get('survey_data'),
            "next_steps": "Submit responses via /api/response/submit then run /api/analysis/run"
        })
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ── Patterns & History ────────────────────────────────────────────────────────
@app.get("/api/patterns/recurring")
def get_recurring_patterns():
    try:
        patterns = memory.get_recurring_patterns()
        return {"status": "success", "patterns": serialize(patterns)}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history/insights")
def get_historical_insights(limit: int = 50):
    try:
        insights = memory.get_historical_insights(limit)
        return {"status": "success", "insights": serialize(insights)}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
