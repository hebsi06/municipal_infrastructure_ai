from flask import Flask, render_template, request, jsonify

import itertools
import math

import pandas as pd


# =========================================================
# ML MODEL ENGINE
# =========================================================

from model_engine import (
    INFRA_TYPES,
    MODEL_VERSION,
    load_or_train,
    global_xai_importance,
    local_feature_contributions,
    rule_population,
)


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)


# Load the trained Random Forest models
MODELS = load_or_train()


# =========================================================
# GENERAL HELPERS
# =========================================================

def clamp(
    value,
    minimum,
    maximum
):

    return max(
        minimum,
        min(
            maximum,
            float(value)
        )
    )


def safe_float(
    value,
    default=0
):

    try:

        number = float(value)

        if math.isfinite(number):

            return number

        return float(default)

    except (
        TypeError,
        ValueError
    ):

        return float(default)


# =========================================================
# PROJECT NORMALIZATION
# =========================================================

def normalized_project(
    project
):

    status = str(
        project.get(
            "status",
            "Existing"
        )
    )


    is_new = (
        1
        if status in {
            "New",
            "New or Proposed",
            "New / Proposed Project",
            "New or Proposed Project"
        }
        else 0
    )


    condition = safe_float(
        project.get(
            "condition",
            55
        ),
        55
    )


    age = max(
        0,
        safe_float(
            project.get(
                "age",
                15
            ),
            15
        )
    )


    if is_new:

        condition = 100

        age = 0


    return {

        "name":
            str(
                project.get(
                    "name",
                    "Unnamed Project"
                )
            ).strip()
            or "Unnamed Project",


        "type":
            str(
                project.get(
                    "type",
                    "Other"
                )
            ),


        "location":
            str(
                project.get(
                    "location",
                    "Unknown"
                )
            ).strip()
            or "Unknown",


        "status":
            status,


        "condition":
            clamp(
                condition,
                0,
                100
            ),


        "age":
            age,


        "population":
            max(
                0,
                safe_float(
                    project.get(
                        "population",
                        12000
                    ),
                    12000
                )
            ),


        "cost":
            max(
                0,
                safe_float(
                    project.get(
                        "cost",
                        8
                    ),
                    8
                )
            ),

    }


# =========================================================
# PRIORITY LABEL
# =========================================================

def priority_label(
    score
):

    score = safe_float(
        score
    )


    if score >= 80:

        return "CRITICAL"


    if score >= 60:

        return "HIGH"


    if score >= 40:

        return "MEDIUM"


    return "LOW"


# =========================================================
# RISK LABEL
#
# IMPORTANT:
# The displayed Risk Level is derived ONLY from
# the single authoritative continuous ML risk score.
# =========================================================

def risk_label(
    score
):

    score = safe_float(
        score
    )


    if score >= 6.7:

        return "HIGH"


    if score >= 3.4:

        return "MEDIUM"


    return "LOW"


# =========================================================
# ML INPUT - PRIORITY MODEL
#
# Priority model expects:
# condition
# age
# population
# cost
# status_new
# type
# =========================================================

def make_priority_input(
    project
):

    return pd.DataFrame([
        {

            "condition":
                project["condition"],

            "age":
                project["age"],

            "population":
                project["population"],

            "cost":
                project["cost"],

            "status_new":
                project["status_new"],

            "type":
                project["type"],

        }
    ])


# =========================================================
# ML INPUT - FUTURE MODELS
#
# Future models expect:
# condition
# age
# population
# cost
# status_new
# type
# horizon
# =========================================================

def make_future_input(
    project,
    horizon
):

    return pd.DataFrame([
        {

            "condition":
                project["condition"],

            "age":
                project["age"],

            "population":
                project["population"],

            "cost":
                project["cost"],

            "status_new":
                project["status_new"],

            "type":
                project["type"],

            "horizon":
                int(horizon),

        }
    ])


# =========================================================
# MODEL PROJECT
# =========================================================

def model_project(
    project
):

    p = normalized_project(
        project
    )


    p["status_new"] = (

        1

        if p["status"] in {
            "New",
            "New or Proposed",
            "New / Proposed Project",
            "New or Proposed Project"
        }

        else 0

    )


    return p


# =========================================================
# ML PRIORITY PREDICTION
# =========================================================

def predict_priority(
    project
):

    row = make_priority_input(
        model_project(
            project
        )
    )


    prediction = (
        MODELS[
            "priority_model"
        ].predict(
            row
        )[0]
    )


    return clamp(
        prediction,
        0,
        100
    )


# =========================================================
# ML DEMAND PREDICTION
# =========================================================

def predict_demand(
    project,
    horizon
):

    row = make_future_input(
        model_project(
            project
        ),
        horizon
    )


    prediction = (
        MODELS[
            "demand_model"
        ].predict(
            row
        )[0]
    )


    return clamp(
        prediction,
        0,
        100
    )


# =========================================================
# ML FUTURE CONDITION PREDICTION
# =========================================================

def predict_condition(
    project,
    horizon
):

    row = make_future_input(
        model_project(
            project
        ),
        horizon
    )


    prediction = (
        MODELS[
            "condition_model"
        ].predict(
            row
        )[0]
    )


    return clamp(
        prediction,
        0,
        100
    )


# =========================================================
# ML CONTINUOUS RISK SCORE
#
# THIS IS THE SINGLE AUTHORITATIVE RISK VALUE.
#
# IMPORTANT:
# The model was trained using future horizons 1, 3 and 5.
# Therefore we do NOT use horizon 0 for this model.
# =========================================================

def predict_risk_score(
    project,
    horizon=3
):

    horizon = int(
        horizon
    )


    if horizon not in {
        1,
        3,
        5
    }:

        horizon = 3


    row = make_future_input(
        model_project(
            project
        ),
        horizon
    )


    prediction = (
        MODELS[
            "risk_score_model"
        ].predict(
            row
        )[0]
    )


    return clamp(
        prediction,
        0,
        10
    )


# =========================================================
# RANDOM FOREST RISK CLASSIFIER
#
# RETAINED AS AN ML ALGORITHM.
#
# It is NOT used as the displayed Risk Level.
# The continuous risk score is used instead so there
# cannot be two conflicting risk levels.
# =========================================================

def predict_risk_class(
    project,
    horizon=3
):

    horizon = int(
        horizon
    )


    if horizon not in {
        1,
        3,
        5
    }:

        horizon = 3


    row = make_future_input(
        model_project(
            project
        ),
        horizon
    )


    prediction = (
        MODELS[
            "risk_model"
        ].predict(
            row
        )[0]
    )


    return str(
        prediction
    ).upper()


# =========================================================
# POPULATION PROJECTION
# =========================================================

def population_projection(
    project,
    horizon
):

    return round(
        rule_population(
            project[
                "population"
            ],
            project[
                "type"
            ],
            horizon
        )
    )


# =========================================================
# MULTI-OBJECTIVE OPTIMIZATION
# =========================================================

def multi_objective_optimization(
    priority,
    risk,
    demand,
    condition,
    population,
    cost
):

    condition_urgency = clamp(
        100 - condition,
        0,
        100
    )


    risk_pressure = clamp(
        risk * 10,
        0,
        100
    )


    population_impact = clamp(
        population / 1000,
        0,
        100
    )


    cost_efficiency = (

        100

        - clamp(
            cost / 40 * 100,
            0,
            100
        )

    )


    weights = {

        "AI Priority":
            0.35,

        "Risk":
            0.20,

        "Future Demand":
            0.15,

        "Future Condition":
            0.15,

        "Population Impact":
            0.10,

        "Cost Efficiency":
            0.05,

    }


    components = {

        "AI Priority":
            priority,

        "Risk":
            risk_pressure,

        "Future Demand":
            demand,

        "Future Condition":
            condition_urgency,

        "Population Impact":
            population_impact,

        "Cost Efficiency":
            cost_efficiency,

    }


    score = sum(

        components[key]
        * weights[key]

        for key in weights

    )


    return {

        "score":
            round(
                clamp(
                    score,
                    0,
                    100
                ),
                1
            ),


        "weights":
            {
                key:
                    round(
                        value * 100
                    )

                for key, value
                in weights.items()
            },


        "components":
            {
                key:
                    round(
                        value,
                        1
                    )

                for key, value
                in components.items()
            },

    }


# =========================================================
# FINAL ACTION
# =========================================================

def determine_final_action(
    risk,
    priorities
):

    risk_score = float(
        risk or 0
    )


    p1 = float(
        (priorities or {}).get(
            "1",
            0
        )
        or 0
    )


    p3 = float(
        (priorities or {}).get(
            "3",
            0
        )
        or 0
    )


    if (
        risk_score >= 7
        or p1 >= 75
    ):

        return "IMPLEMENT NOW"


    elif (
        p3 >= 75
        or p1 >= 50
    ):

        return "MONITOR"


    return "DELAY"


# =========================================================
# FUTURE PRIORITY
# =========================================================

def future_priority(
    project,
    horizon
):

    condition = (
        predict_condition(
            project,
            horizon
        )
    )


    demand = (
        predict_demand(
            project,
            horizon
        )
    )


    risk = (
        predict_risk_score(
            project,
            horizon
        )
    )


    base_priority = (
        predict_priority(
            project
        )
    )


    urgency = (

        (
            100 - condition
        )
        * 0.40

        +

        (
            risk * 10
        )
        * 0.30

        +

        demand
        * 0.15

        +

        min(
            project[
                "population"
            ] / 1000,
            100
        )
        * 0.15

    )


    return round(
        clamp(
            (
                base_priority
                * 0.55
            )
            +
            (
                urgency
                * 0.45
            ),
            0,
            100
        )
    )


# =========================================================
# LOCAL EXPLAINABLE AI
# =========================================================

def local_xai(
    project
):

    p = model_project(
        project
    )


    row = {

        "condition":
            p["condition"],

        "age":
            p["age"],

        "population":
            p["population"],

        "cost":
            p["cost"],

        "status_new":
            p["status_new"],

        "type":
            p["type"],

    }


    reference = {

        "condition":
            70,

        "age":
            10,

        "population":
            20000,

        "cost":
            10,

        "status_new":
            0,

        "type":
            p["type"],

    }


    try:

        return local_feature_contributions(
            MODELS[
                "priority_model"
            ],
            row,
            reference
        )


    except Exception:

        return []


# =========================================================
# COMPLETE PROJECT ANALYSIS
# =========================================================

def analyze_project(
    project
):

    p = model_project(
        project
    )


    # -----------------------------------------------------
    # AI PRIORITY
    # -----------------------------------------------------

    priority = (
        predict_priority(
            p
        )
    )


    # -----------------------------------------------------
    # CURRENT DEMAND
    #
    # Horizon 0 is acceptable for demand only if the
    # trained model handles it. The model is used here
    # consistently with the existing application.
    # -----------------------------------------------------

    current_demand = (
        predict_demand(
            p,
            0
        )
    )


    current_condition = (
        p[
            "condition"
        ]
    )


    # -----------------------------------------------------
    # FUTURE PREDICTIONS
    # -----------------------------------------------------

    future_predictions = {}


    priorities = {

        "0":
            round(
                priority
            )

    }


    conditions = {

        "0":
            round(
                current_condition
            )

    }


    demands = {

        "0":
            round(
                current_demand
            )

    }


    risks = {}


    # -----------------------------------------------------
    # FUTURE RISK / PRIORITY TIMELINE
    #
    # ML future models use 1, 3 and 5 year horizons.
    # -----------------------------------------------------

    for horizon in (
        1,
        3,
        5
    ):

        demand = (
            predict_demand(
                p,
                horizon
            )
        )


        condition = (
            predict_condition(
                p,
                horizon
            )
        )


        risk = (
            predict_risk_score(
                p,
                horizon
            )
        )


        pop = (
            population_projection(
                p,
                horizon
            )
        )


        prio = (
            future_priority(
                p,
                horizon
            )
        )


        future_predictions[
            str(horizon)
        ] = {

            "demand":
                round(
                    demand
                ),

            "condition":
                round(
                    condition
                ),

            "population":
                pop,

            "risk":
                round(
                    risk,
                    1
                ),

            "priority":
                prio,

        }


        priorities[
            str(horizon)
        ] = prio


        conditions[
            str(horizon)
        ] = round(
            condition
        )


        demands[
            str(horizon)
        ] = round(
            demand
        )


        risks[
            str(horizon)
        ] = round(
            risk,
            1
        )


    # -----------------------------------------------------
    # SINGLE AUTHORITATIVE RISK SCORE
    #
    # IMPORTANT FIX:
    #
    # Do NOT use horizon 0.
    # The trained risk-score model uses 1/3/5 year horizons.
    #
    # We use the 3-year prediction as the project's
    # primary risk score.
    # -----------------------------------------------------

    risk = (
        predict_risk_score(
            p,
            3
        )
    )


    risk = round(
        clamp(
            risk,
            0,
            10
        ),
        1
    )


    # -----------------------------------------------------
    # RANDOM FOREST RISK CLASSIFIER
    #
    # This remains part of the ML system, but it is
    # NOT used as the displayed Risk Level.
    # -----------------------------------------------------

    risk_classifier = (
        predict_risk_class(
            p,
            3
        )
    )


    # -----------------------------------------------------
    # SINGLE DISPLAY RISK LEVEL
    #
    # Derived from the same continuous risk score.
    # -----------------------------------------------------

    risk_level = (
        risk_label(
            risk
        )
    )


    # -----------------------------------------------------
    # FINAL 5-YEAR PREDICTION
    # -----------------------------------------------------

    p5 = (
        future_predictions[
            "5"
        ]
    )


    # -----------------------------------------------------
    # MULTI-OBJECTIVE OPTIMIZATION
    # -----------------------------------------------------

    optimization = (
        multi_objective_optimization(

            priority,

            risk,

            p5[
                "demand"
            ],

            p5[
                "condition"
            ],

            p[
                "population"
            ],

            p[
                "cost"
            ]

        )
    )


    # -----------------------------------------------------
    # FINAL ACTION
    # -----------------------------------------------------

    action = (
        determine_final_action(
            risk,
            priorities
        )
    )


    # -----------------------------------------------------
    # GLOBAL XAI
    # -----------------------------------------------------

    feature_importance = (
        global_xai_importance(
            MODELS,
            top_n=8
        )
    )


    # -----------------------------------------------------
    # LOCAL XAI
    # -----------------------------------------------------

    local_explanation = (
        local_xai(
            p
        )
    )


    # -----------------------------------------------------
    # RISK FACTORS
    #
    # These are explanatory indicators.
    # The authoritative risk value remains the ML
    # continuous risk score above.
    # -----------------------------------------------------

    risk_factors = {

        "Condition Deterioration":
            round(
                clamp(
                    (
                        current_condition
                        - p5[
                            "condition"
                        ]
                    )
                    * 2,
                    0,
                    100
                )
            ),


        "Future Demand Pressure":
            round(
                p5[
                    "demand"
                ]
            ),


        "Infrastructure Age":
            round(
                clamp(
                    p[
                        "age"
                    ] * 3,
                    0,
                    100
                )
            ),


        "Population Growth Pressure":
            round(
                clamp(

                    (
                        p5[
                            "population"
                        ]
                        -
                        p[
                            "population"
                        ]
                    )

                    /

                    max(
                        p[
                            "population"
                        ],
                        1
                    )

                    * 100,

                    0,
                    100

                )
            ),

    }


    # -----------------------------------------------------
    # DECISION CONSEQUENCE
    #
    # Uses the SAME authoritative risk score.
    # -----------------------------------------------------

    consequence = {

        "nowCost":
            round(
                p[
                    "cost"
                ],
                2
            ),


        "delayCost":
            round(

                p[
                    "cost"
                ]

                *

                (
                    1

                    +

                    min(
                        risk
                        * 0.04,
                        0.40
                    )
                ),

                2

            ),


        "nowCondition":
            round(
                p5[
                    "condition"
                ]
            ),


        "delayCondition":
            round(

                clamp(

                    p5[
                        "condition"
                    ]

                    -

                    risk
                    * 3.2,

                    5,
                    100

                )

            ),


        "nowRisk":
            round(
                risk,
                1
            ),


        "delayRisk":
            round(

                clamp(

                    risk
                    + 1.8,

                    0,
                    10

                ),

                1

            ),


        "recommendation":
            action,

    }


    # -----------------------------------------------------
    # FINAL RESULT
    # -----------------------------------------------------

    return {

        "name":
            p[
                "name"
            ],


        "type":
            p[
                "type"
            ],


        "status":
            p[
                "status"
            ],


        "location":
            p[
                "location"
            ],


        "condition":
            round(
                current_condition
            ),


        "age":
            round(
                p[
                    "age"
                ]
            ),


        "currentPopulation":
            round(
                p[
                    "population"
                ]
            ),


        "futurePopulation":
            p5[
                "population"
            ],


        "populationServed":
            round(
                p5[
                    "population"
                ]
                * 0.60
            ),


        "currentDemand":
            round(
                current_demand
            ),


        "futureDemand":
            p5[
                "demand"
            ],


        "futureCondition":
            p5[
                "condition"
            ],


        "futurePredictions":
            future_predictions,


        # =================================================
        # SINGLE AUTHORITATIVE RISK VALUES
        # =================================================

        "risk":
            risk,


        "riskScore":
            risk,


        "riskLabel":
            risk_level,


        # Retained ML classifier result for technical use.
        # It does NOT control the displayed risk level.
        "riskClassifier":
            risk_classifier,


        "riskHorizon":
            3,


        "riskProbabilities":
            {},


        "riskFactors":
            risk_factors,


        # =================================================
        # PRIORITY
        # =================================================

        "priority":
            round(
                priority
            ),


        "priorityLabel":
            priority_label(
                priority
            ),


        "priorities":
            priorities,


        "priorityLabels":
            {
                key:
                    priority_label(
                        value
                    )

                for key, value
                in priorities.items()
            },


        "conditions":
            conditions,


        "demands":
            demands,


        "risks":
            risks,


        # =================================================
        # OPTIMIZATION
        # =================================================

        "optimization":
            optimization,


        # =================================================
        # EXPLAINABLE AI
        # =================================================

        "featureImportance":
            feature_importance,


        "localExplainability":
            local_explanation,


        # =================================================
        # PROJECT DATA
        # =================================================

        "cost":
            p[
                "cost"
            ],


        "action":
            action,


        "consequence":
            consequence,


        # =================================================
        # EXPLANATIONS
        # =================================================

        "explanation":
            (
                "The Random Forest models predict "
                "future demand, infrastructure condition "
                "and continuous risk using condition, age, "
                "population, cost, infrastructure type, "
                "status and forecast horizon."
            ),


        "priorityExplanation":
            (
                "Random Forest priority prediction: "
                f"{round(priority)}/100. "
                "The final decision also considers future "
                "risk, demand, condition and population impact."
            ),


        "demandIncrease":
            round(
                max(
                    0,
                    p5[
                        "demand"
                    ]
                    -
                    current_demand
                )
            ),


        "conditionDecline":
            round(
                max(
                    0,
                    current_condition
                    -
                    p5[
                        "condition"
                    ]
                )
            ),


        "modelVersion":
            MODEL_VERSION,

    }


# =========================================================
# SCENARIO STATE
# =========================================================

def scenario_state(
    project,
    mode,
    horizon
):

    p = model_project(
        project
    )


    scenario = dict(
        p
    )


    if mode == "implement":

        scenario[
            "condition"
        ] = max(
            p[
                "condition"
            ],
            90
        )


        scenario[
            "age"
        ] = 0


    else:

        scenario[
            "condition"
        ] = clamp(

            p[
                "condition"
            ]

            -

            (
                4
                +
                2 * horizon
            ),

            5,
            100

        )


        scenario[
            "age"
        ] = (

            p[
                "age"
            ]

            +
            horizon

        )


    scenario[
        "status_new"
    ] = 0


    demand = (
        predict_demand(
            scenario,
            horizon
        )
    )


    condition = (
        predict_condition(
            scenario,
            horizon
        )
    )


    risk = (
        predict_risk_score(
            scenario,
            horizon
        )
    )


    priority = (
        future_priority(
            scenario,
            horizon
        )
    )


    return {

        "condition":
            round(
                condition
            ),


        "demand":
            round(
                demand
            ),


        "risk":
            round(
                risk,
                1
            ),


        "priority":
            priority,

    }


# =========================================================
# HOME ROUTE
# =========================================================

@app.route("/")
def index():

    return render_template(
        "index.html",
        infra_types=INFRA_TYPES
    )


# =========================================================
# ANALYZE MULTIPLE PROJECTS
# =========================================================

@app.route(
    "/api/analyze-multiple",
    methods=[
        "POST"
    ]
)
def analyze_multiple():

    data = request.get_json(
        silent=True
    ) or {}


    projects = data.get(
        "projects",
        []
    )


    if not projects:

        return jsonify({

            "error":
                "Please add at least one infrastructure project."

        }), 400


    try:

        results = [

            analyze_project(
                project
            )

            for project
            in projects

        ]


        results.sort(

            key=lambda x:
                x[
                    "optimization"
                ][
                    "score"
                ],

            reverse=True

        )


        # IMPORTANT:
        # Frontend expects a raw array.
        return jsonify(
            results
        )


    except Exception as error:

        print(
            "MULTIPLE ANALYSIS ERROR:",
            repr(error)
        )


        return jsonify({

            "error":
                f"Unable to analyze project: {error}"

        }), 400


# =========================================================
# WHAT-IF SCENARIO SIMULATOR
# =========================================================

@app.route(
    "/api/advanced/what-if",
    methods=[
        "POST"
    ]
)
def what_if():

    data = request.get_json(
        silent=True
    ) or {}


    project = data.get(
        "project"
    )


    if not project:

        return jsonify({

            "error":
                "Project data is required."

        }), 400


    horizon = max(

        1,

        min(

            5,

            int(
                safe_float(
                    data.get(
                        "horizon",
                        3
                    ),
                    3
                )
            )

        )

    )


    baseline = (
        scenario_state(
            project,
            "delay",
            horizon
        )
    )


    implemented = (
        scenario_state(
            project,
            "implement",
            horizon
        )
    )


    recommendation = (

        "IMPLEMENT NOW"

        if (

            implemented[
                "risk"
            ]
            <
            baseline[
                "risk"
            ]

            or

            implemented[
                "condition"
            ]
            >
            baseline[
                "condition"
            ]

        )

        else

        "MONITOR"

    )


    return jsonify({

        "horizon":
            horizon,


        "baseline":
            baseline,


        "implemented":
            implemented,


        "recommendation":
            recommendation

    })


# =========================================================
# BUDGET-CONSTRAINED OPTIMIZATION
# =========================================================

@app.route(
    "/api/advanced/budget",
    methods=[
        "POST"
    ]
)
def budget_optimize():

    data = request.get_json(
        silent=True
    ) or {}


    projects = [

        model_project(
            project
        )

        for project
        in data.get(
            "projects",
            []
        )

    ]


    budget = max(

        0,

        safe_float(
            data.get(
                "budget",
                0
            ),
            0
        )

    )


    if (
        not projects
        or budget <= 0
    ):

        return jsonify({

            "error":
                "Enter a valid budget and analyze at least one project."

        }), 400


    # -----------------------------------------------------
    # 0/1 KNAPSACK
    #
    # Cost is represented using 0.1 budget units.
    # -----------------------------------------------------

    unit = 0.1


    capacity = int(
        round(
            budget / unit
        )
    )


    costs = [

        int(
            round(
                p[
                    "cost"
                ]
                / unit
            )
        )

        for p
        in projects

    ]


    values = [

        analyze_project(
            p
        )[
            "optimization"
        ][
            "score"
        ]

        for p
        in projects

    ]


    dp = [

        0.0

        for _
        in range(
            capacity + 1
        )

    ]


    keep = [

        [False] *
        (
            capacity + 1
        )

        for _
        in projects

    ]


    for i, (
        cost_i,
        value_i
    ) in enumerate(
        zip(
            costs,
            values
        )
    ):

        if cost_i > capacity:

            continue


        for c in range(

            capacity,

            cost_i - 1,

            -1

        ):

            candidate = (

                dp[
                    c - cost_i
                ]

                +
                value_i

            )


            if candidate > dp[c]:

                dp[c] = candidate

                keep[i][c] = True


    selected = []


    c = capacity


    for i in range(

        len(projects) - 1,

        -1,

        -1

    ):

        if keep[i][c]:

            selected.append(
                i
            )

            c -= costs[i]


    selected.reverse()


    selected_projects = [

        projects[i][
            "name"
        ]

        for i
        in selected

    ]


    total_cost = round(

        sum(

            projects[i][
                "cost"
            ]

            for i
            in selected

        ),

        2

    )


    return jsonify({

        "budget":
            budget,


        "selected":
            selected_projects,


        "totalCost":
            total_cost,


        "remainingBudget":
            round(
                budget
                - total_cost,
                2
            ),


        "method":
            "0/1 Budget-Constrained Optimization"

    })


# =========================================================
# INFRASTRUCTURE DIGITAL TWIN
# FUTURE-STATE SIMULATION
# =========================================================

@app.route(
    "/api/advanced/future-state",
    methods=[
        "POST"
    ]
)
def future_state():

    data = request.get_json(
        silent=True
    ) or {}


    projects = data.get(
        "projects",
        []
    )


    if not projects:

        return jsonify({

            "error":
                "Projects are required."

        }), 400


    states = {}


    for horizon in (
        0,
        1,
        3,
        5
    ):

        rows = []


        for project in projects:

            p = model_project(
                project
            )


            # Future models are trained on 1/3/5.
            # For the current state (0), the original
            # condition is used directly.
            if horizon == 0:

                condition = (
                    p[
                        "condition"
                    ]
                )

                demand = (
                    predict_demand(
                        p,
                        0
                    )
                )

                risk = (
                    predict_risk_score(
                        p,
                        3
                    )
                )

            else:

                condition = (
                    predict_condition(
                        p,
                        horizon
                    )
                )

                demand = (
                    predict_demand(
                        p,
                        horizon
                    )
                )

                risk = (
                    predict_risk_score(
                        p,
                        horizon
                    )
                )


            rows.append({

                "condition":
                    condition,

                "demand":
                    demand,

                "risk":
                    risk,

            })


        states[
            str(horizon)
        ] = {

            "averageCondition":
                round(

                    sum(
                        r[
                            "condition"
                        ]

                        for r
                        in rows
                    )
                    /
                    len(rows)

                ),


            "averageDemand":
                round(

                    sum(
                        r[
                            "demand"
                        ]

                        for r
                        in rows
                    )
                    /
                    len(rows)

                ),


            "averageRisk":
                round(

                    sum(
                        r[
                            "risk"
                        ]

                        for r
                        in rows
                    )
                    /
                    len(rows),

                    1

                ),


            "highRiskAssets":
                sum(

                    1

                    for r
                    in rows

                    if r[
                        "risk"
                    ] >= 6

                ),


            "poorConditionAssets":
                sum(

                    1

                    for r
                    in rows

                    if r[
                        "condition"
                    ] < 50

                ),

        }


    return jsonify({

        "states":
            states,

        "horizons":
            [
                0,
                1,
                3,
                5
            ]

    })


# =========================================================
# INTERVENTION IMPACT PREDICTION
# =========================================================

@app.route(
    "/api/advanced/intervention-impact",
    methods=[
        "POST"
    ]
)
def intervention_impact():

    data = request.get_json(
        silent=True
    ) or {}


    project = data.get(
        "project"
    )


    if not project:

        return jsonify({

            "error":
                "Project data is required."

        }), 400


    baseline = {

        str(h):
            scenario_state(
                project,
                "delay",
                h
            )

        for h
        in (
            1,
            3,
            5
        )

    }


    intervention = {

        str(h):
            scenario_state(
                project,
                "implement",
                h
            )

        for h
        in (
            1,
            3,
            5
        )

    }


    impact = {}


    for h in (
        1,
        3,
        5
    ):

        b = baseline[
            str(h)
        ]


        i = intervention[
            str(h)
        ]


        impact[
            str(h)
        ] = {

            "conditionGain":
                round(

                    i[
                        "condition"
                    ]

                    -
                    b[
                        "condition"
                    ]

                ),


            "riskReduction":
                round(

                    b[
                        "risk"
                    ]

                    -
                    i[
                        "risk"
                    ],

                    1

                ),


            "priorityReduction":
                round(

                    b[
                        "priority"
                    ]

                    -
                    i[
                        "priority"
                    ]

                ),

        }


    return jsonify({

        "baseline":
            baseline,

        "intervention":
            intervention,

        "impact":
            impact

    })


# =========================================================
# PROJECT DEPENDENCY ANALYSIS
# =========================================================

@app.route(
    "/api/advanced/dependencies",
    methods=[
        "POST"
    ]
)
def dependencies():

    data = request.get_json(
        silent=True
    ) or {}


    projects = [

        model_project(
            project
        )

        for project
        in data.get(
            "projects",
            []
        )

    ]


    if not projects:

        return jsonify({

            "error":
                "Projects are required."

        }), 400


    def kind(
        infrastructure_type
    ):

        t = (
            infrastructure_type
            .lower()
        )


        if any(

            x in t

            for x in (
                "water",
                "sewer",
                "drain",
                "storm",
                "irrigation"
            )

        ):

            return "utility"


        if any(

            x in t

            for x in (
                "road",
                "bridge"
            )

        ):

            return "road"


        if (

            "electric"
            in t

            or

            "lighting"
            in t

        ):

            return "power"


        return "other"


    edges = []


    for a, b in itertools.permutations(
        projects,
        2
    ):

        if (

            a[
                "location"
            ].strip().lower()

            !=

            b[
                "location"
            ].strip().lower()

        ):

            continue


        ka = kind(
            a[
                "type"
            ]
        )


        kb = kind(
            b[
                "type"
            ]
        )


        reason = None


        if (
            ka == "utility"
            and kb == "road"
        ):

            reason = (
                "Complete underground utility "
                "work before road restoration."
            )


        elif (
            ka == "road"
            and kb == "power"
        ):

            reason = (
                "Road access can support the "
                "later lighting installation."
            )


        if reason:

            edges.append({

                "before":
                    a[
                        "name"
                    ],


                "after":
                    b[
                        "name"
                    ],


                "location":
                    a[
                        "location"
                    ],


                "reason":
                    reason

            })


    return jsonify({

        "dependencies":
            edges,


        "method":
            "Location-aware infrastructure dependency analysis"

    })


# =========================================================
# MODEL INFORMATION
# =========================================================

@app.route(
    "/api/model-info"
)
def model_info():

    return jsonify({

        "algorithms": [

            "StandardScaler",

            "Random Forest Regressor - Priority Prediction",

            "Random Forest Classifier - Risk Assessment",

            "Random Forest Regressor - Future Demand",

            "Random Forest Regressor - Future Condition",

            "Random Forest Regressor - Continuous Risk Score",

            "Permutation Feature Importance - Global Explainability",

            "Local Model-Agnostic Feature Contributions",

            "Weighted Multi-Objective Optimization",

            "Predictive Analytics - 1/3/5 Years",

            "0/1 Budget-Constrained Optimization",

            "Scenario Simulation",

            "Future-State Aggregation",

            "Intervention Impact Analysis",

            "Dependency Analysis"

        ],


        "metrics":
            MODELS.get(
                "metrics",
                {}
            ),


        "modelVersion":
            MODEL_VERSION

    })


# =========================================================
# RUN FLASK
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )
