import json
from typing import Dict, Any, List
from jira import JIRA
import sys
import os
from groq import Groq

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import config
from memory_layer import memory


class ActionRecommendationAgent:

    def __init__(self):

        # Groq API
        self.groq_api_key = config.GROK_API_KEY
        self.groq_client = Groq(api_key=self.groq_api_key) if self.groq_api_key else None

        # Jira setup
        try:
            self.jira_client = JIRA(
                server=config.JIRA_URL,
                basic_auth=(config.JIRA_EMAIL, config.JIRA_API_TOKEN)
            ) if config.JIRA_URL else None
        except:
            self.jira_client = None


    def generate_actions(self, insights: List[Dict[str, Any]]) -> List[Dict[str, Any]]:

        actions = []

        for insight in insights:

            if insight.get('priority_score', 0) < 0.3:
                continue

            action = self._reason_action(insight)

            action['insight_id'] = insight.get('insight_id')
            action['department'] = insight.get('department')

            if self.jira_client:
                jira_ticket = self._create_jira_ticket(action, insight)
                action['jira_ticket'] = jira_ticket

            action_id = memory.store_action(action)

            action['action_id'] = str(action_id)

            if "_id" in action:
                action["_id"] = str(action["_id"])

            actions.append(action)

        return actions


    def _reason_action(self, insight: Dict[str, Any]) -> Dict[str, Any]:

        prompt = f"""
You are an AI operations consultant.

Based on this customer feedback insight, provide actionable recommendations.

Issue Theme: {insight.get('issue_theme')}
Category: {insight.get('category')}
Frequency: {insight.get('frequency')}
Sentiment: {insight.get('sentiment')} (score {insight.get('sentiment_score')})
Priority Score: {insight.get('priority_score')}

Sample Feedback:
{insight.get('sample_responses')}

Return ONLY JSON:

{{
 "root_cause": "",
 "recommendations": ["", "", ""],
 "expected_impact": "",
 "timeline": "",
 "priority": "high|medium|low"
}}
"""

        try:
            if not self.groq_client:
                print("Groq API key missing. Falling back.")
                raise Exception("Missing API Key")

            print("Calling Groq API...")

            chat_completion = self.groq_client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.7,
                response_format={"type": "json_object"}
            )

            content = chat_completion.choices[0].message.content
            action_data = json.loads(content)

            return action_data

        except Exception as e:
            print("Groq failed:", e)

        # fallback system
        return {
            "root_cause": f"Multiple reports of {insight.get('issue_theme')}",
            "recommendations": [
                f"Investigate {insight.get('category')} issues",
                f"Assign to {insight.get('department')} team",
                "Monitor for resolution"
            ],
            "expected_impact": "Improved customer satisfaction",
            "timeline": "1-2 weeks",
            "priority": "high" if insight.get('priority_score', 0) > 0.7 else "medium"
        }


    def _create_jira_ticket(self, action: Dict[str, Any], insight: Dict[str, Any]) -> str:

        if not self.jira_client:
            return "JIRA not configured"

        try:

            issue_dict = {
                'project': {'key': 'KAN'},
                'summary': f"{insight.get('category')}: {insight.get('issue_theme')}",
                'description': f"""
Root Cause: {action.get('root_cause')}

Recommendations:
{chr(10).join(f"- {r}" for r in action.get('recommendations', []))}

Expected Impact: {action.get('expected_impact')}
Timeline: {action.get('timeline')}

Priority Score: {insight.get('priority_score')}
Frequency: {insight.get('frequency')}
Sentiment: {insight.get('sentiment')}
""",
                'issuetype': {'name': 'Task'},
                'priority': {'name': action.get('priority', 'Medium').capitalize()}
            }

            new_issue = self.jira_client.create_issue(fields=issue_dict)

            return new_issue.key

        except Exception as e:
            return f"JIRA creation failed: {str(e)}"


action_agent = ActionRecommendationAgent()