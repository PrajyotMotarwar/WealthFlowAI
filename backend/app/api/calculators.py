from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.financial.calculators import (
    calculate_cagr,
    calculate_goal_plan,
    calculate_lumpsum,
    calculate_retirement_plan,
    calculate_sip,
    calculate_step_up_sip,
    calculate_swp,
    calculate_xirr,
)
from app.schemas.calculators import (
    CAGRRequest,
    GoalPlanRequest,
    LumpsumRequest,
    RetirementRequest,
    SIPRequest,
    StepUpSIPRequest,
    SWPRequest,
    XIRRRequest,
)

router = APIRouter(prefix="/api/calculators", tags=["calculators"])


@router.post("/sip")
def sip_calc(req: SIPRequest):
    return calculate_sip(req.monthly_investment, req.annual_rate_percent, req.years)


@router.post("/step-up-sip")
def step_up_sip_calc(req: StepUpSIPRequest):
    return calculate_step_up_sip(
        req.monthly_investment, req.annual_rate_percent, req.annual_step_up_percent, req.years
    )


@router.post("/lumpsum")
def lumpsum_calc(req: LumpsumRequest):
    return calculate_lumpsum(req.principal, req.annual_rate_percent, req.years)


@router.post("/swp")
def swp_calc(req: SWPRequest):
    return calculate_swp(
        req.initial_corpus, req.monthly_withdrawal, req.annual_rate_percent, req.years
    )


@router.post("/cagr")
def cagr_calc(req: CAGRRequest):
    return calculate_cagr(req.beginning_value, req.ending_value, req.years)


@router.post("/xirr")
def xirr_calc(req: XIRRRequest):
    try:
        flows = [(item.flow_date, item.amount) for item in req.cashflows]
        return calculate_xirr(flows)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/retirement")
def retirement_calc(req: RetirementRequest):
    try:
        return calculate_retirement_plan(
            current_age=req.current_age,
            retirement_age=req.retirement_age,
            monthly_expense_today=req.monthly_expense_today,
            inflation_rate_percent=req.inflation_rate_percent,
            post_retirement_return_percent=req.post_retirement_return_percent,
            life_expectancy=req.life_expectancy,
            current_corpus=req.current_corpus,
            expected_pre_retirement_return_percent=req.expected_pre_retirement_return_percent,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/goal")
def goal_calc(req: GoalPlanRequest):
    return calculate_goal_plan(
        target_amount_today=req.target_amount_today,
        years=req.years,
        inflation_rate_percent=req.inflation_rate_percent,
        expected_return_percent=req.expected_return_percent,
        current_savings=req.current_savings,
    )
