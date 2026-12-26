# TwinMind AI design

All data is synthetic.

## Layout
backend/app/        db, models, generate (Phase 1); ml/ (2); twin/ (3); simulation/ (4); agent/ (5); api/ (3+)
backend/tests/      pytest
frontend/           React + TypeScript (Phase 6)
docs/, data/

## Tables
Phase 1: companies, suppliers, products, customers, orders, transactions, inventory, marketing_campaigns, business_metrics
Phase 2: model_predictions
Phase 3-4: simulation_scenarios, simulation_results
Phase 5: ai_conversations, decision_history
Phase 7: users

## Rules
- The LLM never calculates; every number comes from Python.
- Scenarios run on a copy of the business state.
