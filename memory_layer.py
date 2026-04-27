from pymongo import MongoClient
from datetime import datetime
from typing import List, Dict, Any, Optional
from bson import ObjectId
from config import config


class MemoryLayer:

    def __init__(self):

        try:
            self.client = MongoClient(
                config.MONGODB_URI,
                serverSelectionTimeoutMS=2000
            )

            # test connection
            self.client.server_info()

            self.db = self.client[config.MONGODB_DB]

            self.use_mock = False

        except Exception:
            print("⚠️ MongoDB not available, using in-memory storage")

            self.use_mock = True

            self.mock_db = {
                "surveys": [],
                "responses": [],
                "insights": [],
                "actions": [],
                "patterns": []
            }

        if not self.use_mock:
            self.surveys = self.db.surveys
            self.responses = self.db.responses
            self.insights = self.db.insights
            self.actions = self.db.actions
            self.patterns = self.db.patterns

    # -------------------------------------------------
    # Utility
    # -------------------------------------------------

    def _convert_objectid(self, doc):

        if not doc:
            return doc

        if "_id" in doc:
            doc["_id"] = str(doc["_id"])

        return doc

    # -------------------------------------------------
    # Store Methods
    # -------------------------------------------------

    def store_survey(self, survey_data: Dict[str, Any]) -> str:

        survey_data["created_at"] = datetime.utcnow()

        if self.use_mock:
            survey_data["_id"] = str(len(self.mock_db["surveys"]))
            self.mock_db["surveys"].append(survey_data)
            return survey_data["_id"]

        result = self.surveys.insert_one(survey_data)

        return str(result.inserted_id)

    def store_response(self, response_data: Dict[str, Any]) -> str:

        response_data["submitted_at"] = datetime.utcnow()

        if self.use_mock:
            response_data["_id"] = str(len(self.mock_db["responses"]))
            self.mock_db["responses"].append(response_data)
            return response_data["_id"]

        result = self.responses.insert_one(response_data)

        return str(result.inserted_id)

    def store_insight(self, insight_data: Dict[str, Any]) -> str:

        insight_data["extracted_at"] = datetime.utcnow()

        if self.use_mock:
            insight_data["_id"] = str(len(self.mock_db["insights"]))
            self.mock_db["insights"].append(insight_data)
            return insight_data["_id"]

        result = self.insights.insert_one(insight_data)

        return str(result.inserted_id)

    def store_action(self, action_data: Dict[str, Any]) -> str:

        action_data["created_at"] = datetime.utcnow()

        if self.use_mock:
            action_data["_id"] = str(len(self.mock_db["actions"]))
            self.mock_db["actions"].append(action_data)
            return action_data["_id"]

        result = self.actions.insert_one(action_data)

        return str(result.inserted_id)

    def store_pattern(self, pattern_data: Dict[str, Any]) -> str:

        pattern_data["detected_at"] = datetime.utcnow()

        if self.use_mock:
            pattern_data["_id"] = str(len(self.mock_db["patterns"]))
            self.mock_db["patterns"].append(pattern_data)
            return pattern_data["_id"]

        result = self.patterns.insert_one(pattern_data)

        return str(result.inserted_id)

    # -------------------------------------------------
    # Insight Retrieval
    # -------------------------------------------------

    def get_historical_insights(self, limit: int = 50) -> List[Dict[str, Any]]:

        if self.use_mock:
            return self.mock_db["insights"][-limit:]

        insights = list(
            self.insights
            .find()
            .sort("extracted_at", -1)
            .limit(limit)
        )

        return [self._convert_objectid(i) for i in insights]

    # -------------------------------------------------
    # Recurring Pattern Detection
    # -------------------------------------------------

    def get_recurring_patterns(self, min_frequency: int = 2):

        if self.use_mock:
            return []

        pipeline = [
            {
                "$group": {
                    "_id": "$issue_theme",
                    "count": {"$sum": 1},
                    "avg_sentiment": {"$avg": "$sentiment_score"},
                    "departments": {"$addToSet": "$department"}
                }
            },
            {
                "$match": {
                    "count": {"$gte": min_frequency}
                }
            },
            {
                "$sort": {"count": -1}
            }
        ]

        patterns = list(self.insights.aggregate(pipeline))

        return patterns

    # -------------------------------------------------
    # Context for Next Survey Generation
    # -------------------------------------------------

    def get_survey_context(self) -> Dict[str, Any]:

        recent_insights = self.get_historical_insights(20)

        recurring_patterns = self.get_recurring_patterns()

        recent_issues = []
        priority_areas = []

        for insight in recent_insights:

            if insight.get("issue_theme"):
                recent_issues.append(insight["issue_theme"])

            if insight.get("priority_score", 0) > 0.7:
                priority_areas.append(insight.get("category"))

        recurring = [p["_id"] for p in recurring_patterns]

        return {
            "recent_issues": list(set(recent_issues)),
            "recurring_patterns": list(set(recurring)),
            "priority_areas": list(set(priority_areas))
        }

    # -------------------------------------------------
    # Response Retrieval
    # -------------------------------------------------

    def get_responses_for_analysis(
        self,
        survey_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:

        if self.use_mock:

            if survey_id:
                return [
                    r for r in self.mock_db["responses"]
                    if r.get("survey_id") == survey_id
                ]

            return self.mock_db["responses"]

        query = {"survey_id": survey_id} if survey_id else {}

        responses = list(self.responses.find(query))

        return [self._convert_objectid(r) for r in responses]

    # -------------------------------------------------
    # Action History
    # -------------------------------------------------

    def get_action_history(
        self,
        department: Optional[str] = None
    ) -> List[Dict[str, Any]]:

        if self.use_mock:

            if department:
                return [
                    a for a in self.mock_db["actions"]
                    if a.get("department") == department
                ]

            return self.mock_db["actions"]

        query = {"department": department} if department else {}

        actions = list(
            self.actions
            .find(query)
            .sort("created_at", -1)
        )

        return [self._convert_objectid(a) for a in actions]


memory = MemoryLayer()