from typing import TypedDict, Annotated, Sequence
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage
import operator
from agents import survey_agent, insight_agent, action_agent
from memory_layer import memory

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    business_context: str
    survey_data: dict
    survey_id: str
    responses_collected: bool
    insights: dict
    actions: list
    next_step: str

class ExperienceIntelligenceOrchestrator:
    def __init__(self):
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        workflow = StateGraph(AgentState)
        
        workflow.add_node("generate_survey", self._generate_survey_node)
        workflow.add_node("extract_insights", self._extract_insights_node)
        workflow.add_node("recommend_actions", self._recommend_actions_node)
        workflow.add_node("learn_and_adapt", self._learn_and_adapt_node)
        
        workflow.set_entry_point("generate_survey")
        
        workflow.add_edge("generate_survey", "extract_insights")
        workflow.add_edge("extract_insights", "recommend_actions")
        workflow.add_edge("recommend_actions", "learn_and_adapt")
        workflow.add_edge("learn_and_adapt", END)
        
        return workflow.compile()
    
    def _generate_survey_node(self, state: AgentState) -> AgentState:
        business_context = state.get('business_context', 'General customer feedback')
        survey_data = survey_agent.generate_survey(business_context)
        
        state['survey_data'] = survey_data
        state['survey_id'] = survey_data.get('survey_id')
        state['next_step'] = 'extract_insights'
        
        return state
    
    def _extract_insights_node(self, state: AgentState) -> AgentState:
        survey_id = state.get('survey_id')
        
        if not survey_id:
            state['insights'] = {"error": "No survey ID"}
            return state
        
        insights = insight_agent.extract_insights(survey_id)
        state['insights'] = insights
        state['next_step'] = 'recommend_actions'
        
        return state
    
    def _recommend_actions_node(self, state: AgentState) -> AgentState:
        insights = state.get('insights', {})
        insight_list = insights.get('insights', [])
        
        if not insight_list:
            state['actions'] = []
            return state
        
        actions = action_agent.generate_actions(insight_list)
        state['actions'] = actions
        state['next_step'] = 'learn_and_adapt'
        
        return state
    
    def _learn_and_adapt_node(self, state: AgentState) -> AgentState:
        insights = state.get('insights', {}).get('insights', [])
        
        for insight in insights:
            if insight.get('frequency', 0) >= 2:
                pattern_data = {
                    'issue_theme': insight.get('issue_theme'),
                    'category': insight.get('category'),
                    'frequency': insight.get('frequency'),
                    'avg_sentiment': insight.get('sentiment_score'),
                    'department': insight.get('department'),
                    'priority_score': insight.get('priority_score')
                }
                memory.store_pattern(pattern_data)
        
        state['next_step'] = 'complete'
        return state
    
    def run_cycle(self, business_context: str) -> dict:
        initial_state = {
            'messages': [],
            'business_context': business_context,
            'survey_data': {},
            'survey_id': '',
            'responses_collected': False,
            'insights': {},
            'actions': [],
            'next_step': 'generate_survey'
        }
        
        result = self.workflow.invoke(initial_state)
        return result
    
    def process_survey_responses(self, survey_id: str) -> dict:
        state = {
            'messages': [],
            'business_context': '',
            'survey_data': {},
            'survey_id': survey_id,
            'responses_collected': True,
            'insights': {},
            'actions': [],
            'next_step': 'extract_insights'
        }
        
        state = self._extract_insights_node(state)
        state = self._recommend_actions_node(state)
        state = self._learn_and_adapt_node(state)
        
        return state

orchestrator = ExperienceIntelligenceOrchestrator()
