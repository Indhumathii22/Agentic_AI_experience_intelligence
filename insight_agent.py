from typing import Dict, Any, List
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from memory_layer import memory
from nlp_utils import nlp_processor


class InsightExtractionAgent:

    def __init__(self):
        self.nlp = nlp_processor

    def extract_insights(self, survey_id: str) -> Dict[str, Any]:

        # ── FIX: try both string and ObjectId forms ──────────────────────────
        responses = memory.get_responses_for_analysis(survey_id)

        if not responses:
            # Fallback: try querying with raw string if ObjectId lookup failed
            print(f"[InsightAgent] No responses found for survey_id='{survey_id}'")
            return {
                "error": f"No responses found for survey_id '{survey_id}'. "
                         f"Make sure you loaded data with this exact ID.",
                "insights": [],
                "total_responses": 0,
                "overall_sentiment": 0.5,
                "avg_rating": None
            }

        text_responses = []
        ratings = []
        response_users = []

        for response in responses:
            user_id = response.get("user_id")
            for answer in response.get('answers', []):
                ans_type = answer.get('type', '')
                val = answer.get('value')

                if ans_type == 'text' and val and str(val).strip():
                    text_responses.append(str(val).strip())
                    response_users.append(user_id)

                elif ans_type == 'rating' and val is not None:
                    try:
                        ratings.append(float(val))
                    except (ValueError, TypeError):
                        pass

        print(f"[InsightAgent] Found {len(responses)} responses, "
              f"{len(text_responses)} text answers, {len(ratings)} ratings")

        if not text_responses:
            return {
                "error": "Responses exist but contain no text answers to analyse. "
                         "Check that your data has answers with type='text'.",
                "insights": [],
                "total_responses": len(responses),
                "overall_sentiment": 0.5,
                "avg_rating": sum(ratings) / len(ratings) if ratings else None
            }

        # ── Sentiment analysis ────────────────────────────────────────────────
        sentiments = []
        for text in text_responses:
            try:
                sentiments.append(self.nlp.analyze_sentiment(text))
            except Exception as e:
                print(f"[InsightAgent] Sentiment error: {e}")
                sentiments.append({'polarity': 0.0, 'sentiment': 'neutral', 'score': 0.5})

        # ── Clustering ────────────────────────────────────────────────────────
        try:
            # Scale clusters to dataset size sensibly
            n = len(text_responses)
            if n < 10:
                n_clusters = 2
            elif n < 50:
                n_clusters = 3
            elif n < 200:
                n_clusters = 5
            else:
                n_clusters = 7

            labels, themes = self.nlp.cluster_feedback(text_responses, n_clusters=n_clusters)
        except Exception as e:
            print(f"[InsightAgent] Clustering failed: {e}")
            labels = [0] * len(text_responses)
            themes = ['general_feedback']

        # ── Store user→cluster mapping ────────────────────────────────────────
        for i, label in enumerate(labels):
            user = response_users[i] if i < len(response_users) else None
            if user and i < len(themes):
                try:
                    memory.store_pattern({
                        "user_id": user,
                        "cluster_id": int(label),
                        "cluster_theme": themes[label] if label < len(themes) else "general",
                        "survey_id": survey_id
                    })
                except Exception as e:
                    print(f"[InsightAgent] Pattern store error: {e}")

        # ── Build insights per cluster ────────────────────────────────────────
        insights = []
        total_responses = len(text_responses)

        for cluster_id, theme in enumerate(themes):

            cluster_indices = [
                i for i in range(len(text_responses))
                if i < len(labels) and labels[i] == cluster_id
            ]

            if not cluster_indices:
                continue

            cluster_responses = [text_responses[i] for i in cluster_indices]
            cluster_sentiments = [sentiments[i] for i in cluster_indices]

            avg_sentiment = (
                sum(s['score'] for s in cluster_sentiments) / len(cluster_sentiments)
                if cluster_sentiments else 0.5
            )

            frequency = len(cluster_responses)
            priority = self.nlp.calculate_priority_score(
                frequency, avg_sentiment, total_responses
            )

            category = self._categorize_issue(theme)
            department = self._map_to_department(category)

            insight = {
                'survey_id': survey_id,
                'issue_theme': theme,
                'category': category,
                'frequency': frequency,
                'sentiment_score': round(avg_sentiment, 4),
                'sentiment': (
                    'positive' if avg_sentiment > 0.6
                    else 'negative' if avg_sentiment < 0.4
                    else 'neutral'
                ),
                'priority_score': priority,
                'department': department,
                'sample_responses': cluster_responses[:3]
            }

            # ── FIX: safely convert ObjectId ─────────────────────────────────
            try:
                result = memory.store_insight(insight)
                # store_insight may return InsertOneResult or just the _id
                if hasattr(result, 'inserted_id'):
                    insight['insight_id'] = str(result.inserted_id)
                else:
                    insight['insight_id'] = str(result)
            except Exception as e:
                print(f"[InsightAgent] Failed to store insight: {e}")
                insight['insight_id'] = f"cluster_{cluster_id}"

            # Remove _id if MongoDB added it (not JSON serializable)
            insight.pop('_id', None)

            insights.append(insight)

        # Sort by priority descending
        insights.sort(key=lambda x: x.get('priority_score', 0), reverse=True)

        overall_sentiment = (
            sum(s['score'] for s in sentiments) / len(sentiments)
            if sentiments else 0.5
        )

        return {
            'survey_id': survey_id,
            'total_responses': len(responses),
            'insights': insights,
            'overall_sentiment': round(overall_sentiment, 4),
            'avg_rating': round(sum(ratings) / len(ratings), 2) if ratings else None
        }

    def _categorize_issue(self, theme: str) -> str:
        if not theme:
            return 'General'

        categories = {
            'login|authentication|password|access|account|signin': 'Authentication',
            'delivery|shipping|order|late|arrived|package|courier': 'Logistics',
            'support|help|response|customer service|staff|rude|service': 'Customer Support',
            'payment|billing|charge|refund|money|price|cost|expensive': 'Billing',
            'bug|error|crash|broken|glitch|issue|problem|fix': 'Technical',
            'feature|functionality|missing|improvement|update|add': 'Product',
            'slow|performance|speed|lag|wait|queue|time': 'Performance',
            'food|taste|quality|fresh|cold|hot|meal|menu': 'Food Quality',
            'clean|dirty|hygiene|bathroom|restroom|smell': 'Cleanliness',
        }

        theme_lower = theme.lower()
        for keywords, category in categories.items():
            if any(kw in theme_lower for kw in keywords.split('|')):
                return category

        return 'General'

    def _map_to_department(self, category: str) -> str:
        dept_mapping = {
            'Authentication': 'Engineering',
            'Technical': 'Engineering',
            'Performance': 'Engineering',
            'Logistics': 'Operations',
            'Customer Support': 'Customer Success',
            'Billing': 'Finance',
            'Product': 'Product Management',
            'Food Quality': 'Operations',
            'Cleanliness': 'Operations',
            'General': 'Customer Success'
        }
        return dept_mapping.get(category, 'Customer Success')


insight_agent = InsightExtractionAgent()
