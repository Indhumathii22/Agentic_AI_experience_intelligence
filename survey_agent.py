import requests
import json
from typing import Dict, Any
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import config
from memory_layer import memory


class SurveyGenerationAgent:

    def __init__(self):
        self.api_key = config.GEMINI_API_KEY
        self.url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={self.api_key}"
    def generate_clustered_surveys(self, business_context: str):
        patterns = memory.get_recurring_patterns()
        surveys = []
        for pattern in patterns[:3]:
            issue = pattern.get("_id")
            prompt_context = f"""
    Business Context: {business_context}
    Customer Problem Cluster:
    {issue}
    Generate a survey specifically to investigate this issue.
    """
            survey = self.generate_survey(prompt_context)
            survey["target_cluster"] = issue
            surveys.append(survey)
        return surveys
    def generate_survey(self, business_context: str, survey_type: str = "customer_feedback") -> Dict[str, Any]:

        historical_context = memory.get_survey_context()

        prompt = f"""
You are an intelligent survey generation agent.

Generate a contextual survey based on the following:

Business Context: {business_context}
Survey Type: {survey_type}

Historical Insights:
Recent Issues: {', '.join(historical_context.get('recent_issues', [])[:5])}
Recurring Patterns: {', '.join(historical_context.get('recurring_patterns', [])[:5])}
Priority Areas: {', '.join(historical_context.get('priority_areas', [])[:3])}

Requirements:
- Generate 5 to 8 questions
- Include rating and open-ended questions
- Focus on customer experience problems
- Adapt questions based on historical issues

Return ONLY valid JSON with this format:

{{
"title": "Survey Title",
"description": "Survey description",
"questions": [
{{
"id": "q1",
"type": "rating|text|multiple_choice",
"question": "Question text",
"options": ["option1", "option2"], // **REQUIRED** if type is "multiple_choice", otherwise omit
"required": true
}}
],
"context_used": ["list of insights used"]
}}
"""

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ]
        }

        try:
            response = requests.post(self.url, json=payload)
            result = response.json()

            text = result["candidates"][0]["content"]["parts"][0]["text"]

            # remove markdown formatting if Gemini returns ```json
            if text.startswith("```"):
                text = text.replace("```json", "").replace("```", "").strip()

            survey_data = json.loads(text)

            survey_data["business_context"] = business_context
            survey_data["survey_type"] = survey_type

            survey_id = memory.store_survey(survey_data)
            survey_data["survey_id"] = str(survey_id)

            return survey_data

        except Exception as e:

            # fallback survey if Gemini fails
            fallback_survey = {
                "title": "Customer Feedback Survey",
                "description": "Help us improve your experience",
                "questions": [
                    {
                        "id": "q1",
                        "type": "rating",
                        "question": "How satisfied are you with our service?",
                        "required": True
                    },
                    {
                        "id": "q2",
                        "type": "multiple_choice",
                        "question": "What is the primary reason for your score?",
                        "options": ["Price", "Quality", "Customer Service", "Other"],
                        "required": True
                    },
                    {
                        "id": "q3",
                        "type": "text",
                        "question": "What can we improve?",
                        "required": False
                    }
                ],
                "business_context": business_context,
                "survey_type": survey_type
            }

            survey_id = memory.store_survey(fallback_survey)
            fallback_survey["survey_id"] = str(survey_id)

            return fallback_survey


survey_agent = SurveyGenerationAgent()