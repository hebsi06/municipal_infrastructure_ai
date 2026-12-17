import os
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor
)
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    mean_absolute_error,
    r2_score
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (
    OneHotEncoder,
    StandardScaler
)


# =========================================================
# PATHS
# =========================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

MODEL_DIR = os.path.join(
    BASE_DIR,
    "models"
)

DATA_DIR = os.path.join(
    BASE_DIR,
    "data"
)

MODEL_PATH = os.path.join(
    MODEL_DIR,
    "municipal_ai_models.joblib"
)

MODEL_VERSION = 2


# =========================================================
# INFRASTRUCTURE TYPES
# =========================================================

INFRA_TYPES = [

    "Road",
    "Bridge",
    "Drainage",
    "Water Supply",
    "Sewerage",
    "Public Building",
    "School",
    "Hospital",
    "Primary Health Centre",
    "Government Office",
    "Bus Terminal",
    "Railway Infrastructure",
    "Street Lighting",
    "Electricity Infrastructure",
    "Solid Waste Management",
    "Public Park",
    "Stormwater System",
    "Flood Control",
    "Irrigation",
    "Public Housing",
    "Market",
    "Community Centre",
    "Fire Station",
    "Police Station",
    "Other"

]


# =========================================================
# INFRASTRUCTURE FACTORS
# =========================================================

TYPE_FACTOR = {

    "Road": 8,

    "Bridge": 7,

    "Drainage": 9,

    "Water Supply": 12,

    "Sewerage": 10,

    "Public Building": 7,

    "School": 8,

    "Hospital": 11,

    "Primary Health Centre": 10,

    "Government Office": 6,

    "Bus Terminal": 8,

    "Railway Infrastructure": 8,

    "Street Lighting": 5,

    "Electricity Infrastructure": 12,

    "Solid Waste Management": 9,

    "Public Park": 5,

    "Stormwater System": 9,

    "Flood Control": 12,

    "Irrigation": 8,

    "Public Housing": 10,

    "Market": 7,

    "Community Centre": 6,

    "Fire Station": 10,

    "Police Station": 10,

    "Other": 6

}


# =========================================================
# POPULATION GROWTH RATES
# =========================================================

GROWTH_RATES = {

    "Road": 0.025,

    "Bridge": 0.022,

    "Drainage": 0.020,

    "Water Supply": 0.030,

    "Sewerage": 0.028,

    "Public Building": 0.018,

    "School": 0.022,

    "Hospital": 0.030,

    "Primary Health Centre": 0.025,

    "Government Office": 0.015,

    "Bus Terminal": 0.028,

    "Railway Infrastructure": 0.025,

    "Street Lighting": 0.020,

    "Electricity Infrastructure": 0.028,

    "Solid Waste Management": 0.027,

    "Public Park": 0.018,

    "Stormwater System": 0.022,

    "Flood Control": 0.020,

    "Irrigation": 0.018,

    "Public Housing": 0.030,

    "Market": 0.025,

    "Community Centre": 0.020,

    "Fire Station": 0.020,

    "Police Station": 0.020,

    "Other": 0.022

}


# =========================================================
# BASIC HELPER
# =========================================================

def clamp(
    value,
    low,
    high
):

    return float(
        np.clip(
            value,
            low,
            high
        )
    )


# =========================================================
# POPULATION PROJECTION
# =========================================================

def rule_population(
    population,
    infra_type,
    horizon
):

    rate = GROWTH_RATES.get(
        infra_type,
        0.022
    )

    return (

        population

        * (
            (1 + rate)
            ** horizon
        )

    )


# =========================================================
# DEMAND TARGET GENERATION
# =========================================================

def rule_demand(
    population,
    infra_type,
    age,
    condition,
    horizon
):

    future_population = rule_population(

        population,

        infra_type,

        horizon

    )


    population_growth = (

        (
            future_population
            - population
        )

        / max(
            population,
            1
        )

    ) * 100


    type_factor = TYPE_FACTOR.get(

        infra_type,

        6

    )


    demand = (

        25

        + population_growth * 1.4

        + type_factor

        + min(
            age * 0.5,
            12
        )

        + max(
            0,
            (70 - condition) * 0.25
        )

    )


    if horizon > 0:

        demand += (

            population_growth * 1.8

            + type_factor * 0.4

        )


    return clamp(

        demand,

        10,

        100

    )


# =========================================================
# CONDITION TARGET GENERATION
# =========================================================

def rule_condition(
    condition,
    age,
    demand,
    horizon
):

    deterioration = (

        age
        * 0.8
        * (
            horizon / 5.0
        )

        +

        max(
            0,
            demand - 50
        )
        * 0.22
        * (
            horizon / 5.0
        )

    )


    return clamp(

        condition
        - deterioration,

        5,

        100

    )


# =========================================================
# RISK TARGET GENERATION
# =========================================================

def rule_risk(
    condition,
    future_condition,
    age,
    current_demand,
    future_demand
):

    deterioration = max(

        0,

        condition
        - future_condition

    )


    demand_pressure = max(

        0,

        future_demand
        - current_demand

    )


    risk = (

        (
            100
            - future_condition
        )
        * 0.045

        +

        deterioration
        * 0.035

        +

        min(
            age,
            30
        )
        * 0.07

        +

        demand_pressure
        * 0.035

    )


    return clamp(

        risk,

        0,

        10

    )


# =========================================================
# PRIORITY TARGET GENERATION
# =========================================================

def rule_priority(
    condition,
    demand,
    risk,
    population,
    cost,
    age
):

    condition_factor = (

        100
        - condition

    )


    population_factor = clamp(

        population / 1000,

        0,

        100

    )


    cost_factor = clamp(

        cost * 2,

        0,

        100

    )


    score = (

        condition_factor
        * 0.25

        +

        demand
        * 0.25

        +

        risk
        * 7

        +

        population_factor
        * 0.10

        +

        age
        * 0.20

        +

        cost_factor
        * 0.05

    )


    return clamp(

        score,

        0,

        100

    )


# =========================================================
# SYNTHETIC MUNICIPAL TRAINING DATA
# =========================================================

def make_training_data(
    n=5000,
    seed=42
):

    rng = np.random.default_rng(
        seed
    )


    types = rng.choice(

        INFRA_TYPES,

        n

    )


    status_new = rng.choice(

        [0, 1],

        n,

        p=[
            0.82,
            0.18
        ]

    )


    age = rng.integers(

        0,

        41,

        n

    ).astype(float)


    condition = rng.uniform(

        25,

        98,

        n

    )


    population = rng.integers(

        3000,

        100000,

        n

    ).astype(float)


    cost = rng.uniform(

        1,

        40,

        n

    )


    # New / proposed infrastructure.

    condition = np.where(

        status_new == 1,

        100,

        condition

    )


    age = np.where(

        status_new == 1,

        0,

        age

    )


    # Include current and future horizons.

    horizons = rng.choice(

        [0, 1, 3, 5],

        n

    )


    future_population = np.array([

        rule_population(

            p,

            t,

            h

        )

        for p, t, h in zip(

            population,

            types,

            horizons

        )

    ])


    current_demand = np.array([

        rule_demand(

            p,

            t,

            a,

            c,

            0

        )

        for p, t, a, c in zip(

            population,

            types,

            age,

            condition

        )

    ])


    future_demand = np.array([

        rule_demand(

            p,

            t,

            a,

            c,

            h

        )

        for p, t, a, c, h in zip(

            population,

            types,

            age,

            condition,

            horizons

        )

    ])


    future_condition = np.array([

        rule_condition(

            c,

            a,

            d,

            h

        )

        for c, a, d, h in zip(

            condition,

            age,

            future_demand,

            horizons

        )

    ])


    risk = np.array([

        rule_risk(

            c,

            fc,

            a,

            cd,

            fd

        )

        for c, fc, a, cd, fd in zip(

            condition,

            future_condition,

            age,

            current_demand,

            future_demand

        )

    ])


    priority = np.array([

        rule_priority(

            c,

            cd,

            r,

            p,

            co,

            a

        )

        for c, cd, r, p, co, a in zip(

            condition,

            current_demand,

            risk,

            population,

            cost,

            age

        )

    ])


    # Small controlled noise gives the Random Forest
    # a realistic prediction-learning task.

    priority = np.clip(

        priority
        + rng.normal(
            0,
            2.0,
            n
        ),

        0,

        100

    )


    future_demand = np.clip(

        future_demand
        + rng.normal(
            0,
            1.5,
            n
        ),

        0,

        100

    )


    future_condition = np.clip(

        future_condition
        + rng.normal(
            0,
            1.2,
            n
        ),

        5,

        100

    )


    risk = np.clip(

        risk
        + rng.normal(
            0,
            0.15,
            n
        ),

        0,

        10

    )


    risk_class = np.where(

        risk >= 8,

        "CRITICAL",

        np.where(

            risk >= 6,

            "HIGH",

            np.where(

                risk >= 3,

                "MEDIUM",

                "LOW"

            )

        )

    )


    return pd.DataFrame({

        "type":
            types,

        "status_new":
            status_new,

        "condition":
            condition,

        "age":
            age,

        "population":
            population,

        "cost":
            cost,

        "horizon":
            horizons,

        "current_demand":
            current_demand,

        "future_demand":
            future_demand,

        "future_condition":
            future_condition,

        "priority_target":
            priority,

        "risk_target":
            risk,

        "risk_class":
            risk_class,

        "future_population":
            future_population

    })


# =========================================================
# PREPROCESSING
# =========================================================

def build_preprocessor(
    numeric_features,
    categorical_features
):

    return ColumnTransformer([

        (

            "num",

            StandardScaler(),

            numeric_features

        ),

        (

            "cat",

            OneHotEncoder(
                handle_unknown="ignore"
            ),

            categorical_features

        )

    ])


# =========================================================
# PIPELINE
# =========================================================

def make_pipeline(
    model,
    numeric_features,
    categorical_features
):

    return Pipeline([

        (

            "preprocess",

            build_preprocessor(

                numeric_features,

                categorical_features

            )

        ),

        (

            "model",

            model

        )

    ])


# =========================================================
# TRAIN ALL AI MODELS
# =========================================================

def train_models():

    os.makedirs(

        MODEL_DIR,

        exist_ok=True

    )


    os.makedirs(

        DATA_DIR,

        exist_ok=True

    )


    df = make_training_data()


    # Save training dataset.

    df.to_csv(

        os.path.join(

            DATA_DIR,

            "synthetic_municipal_training_data.csv"

        ),

        index=False

    )


    base_features = [

        "condition",

        "age",

        "population",

        "cost",

        "status_new",

        "type"

    ]


    future_features = (

        base_features

        + [

            "horizon"
        ]

    )


    # =====================================================
    # RANDOM FOREST REGRESSOR
    # PRIORITY PREDICTION
    # =====================================================

    Xp_train, Xp_test, yp_train, yp_test = (

        train_test_split(

            df[base_features],

            df[
                "priority_target"
            ],

            test_size=0.20,

            random_state=42

        )

    )


    priority_model = make_pipeline(

        RandomForestRegressor(

            n_estimators=220,

            max_depth=14,

            min_samples_leaf=3,

            random_state=42,

            n_jobs=-1

        ),

        [

            "condition",

            "age",

            "population",

            "cost",

            "status_new"

        ],

        [

            "type"

        ]

    )


    priority_model.fit(

        Xp_train,

        yp_train

    )


    priority_pred = (

        priority_model.predict(

            Xp_test

        )

    )


    # =====================================================
    # RANDOM FOREST CLASSIFIER
    # RISK LEVEL
    # =====================================================

    Xr_train, Xr_test, yr_train, yr_test = (

        train_test_split(

            df[future_features],

            df[
                "risk_class"
            ],

            test_size=0.20,

            random_state=42,

            stratify=df[
                "risk_class"
            ]

        )

    )


    risk_model = make_pipeline(

        RandomForestClassifier(

            n_estimators=220,

            max_depth=14,

            min_samples_leaf=3,

            random_state=42,

            n_jobs=-1,

            class_weight="balanced"

        ),

        [

            "condition",

            "age",

            "population",

            "cost",

            "status_new",

            "horizon"

        ],

        [

            "type"

        ]

    )


    risk_model.fit(

        Xr_train,

        yr_train

    )


    risk_pred = (

        risk_model.predict(

            Xr_test

        )

    )


    # =====================================================
    # RANDOM FOREST REGRESSOR
    # FUTURE DEMAND
    # =====================================================

    Xd_train, Xd_test, yd_train, yd_test = (

        train_test_split(

            df[future_features],

            df[
                "future_demand"
            ],

            test_size=0.20,

            random_state=42

        )

    )


    demand_model = make_pipeline(

        RandomForestRegressor(

            n_estimators=220,

            max_depth=14,

            min_samples_leaf=3,

            random_state=42,

            n_jobs=-1

        ),

        [

            "condition",

            "age",

            "population",

            "cost",

            "status_new",

            "horizon"

        ],

        [

            "type"

        ]

    )


    demand_model.fit(

        Xd_train,

        yd_train

    )


    demand_pred = (

        demand_model.predict(

            Xd_test

        )

    )


    # =====================================================
    # RANDOM FOREST REGRESSOR
    # FUTURE CONDITION
    # =====================================================

    Xc_train, Xc_test, yc_train, yc_test = (

        train_test_split(

            df[future_features],

            df[
                "future_condition"
            ],

            test_size=0.20,

            random_state=42

        )

    )


    condition_model = make_pipeline(

        RandomForestRegressor(

            n_estimators=220,

            max_depth=14,

            min_samples_leaf=3,

            random_state=42,

            n_jobs=-1

        ),

        [

            "condition",

            "age",

            "population",

            "cost",

            "status_new",

            "horizon"

        ],

        [

            "type"

        ]

    )


    condition_model.fit(

        Xc_train,

        yc_train

    )


    condition_pred = (

        condition_model.predict(

            Xc_test

        )

    )


    # =====================================================
    # RANDOM FOREST REGRESSOR
    # CONTINUOUS RISK SCORE
    # =====================================================

    Xs_train, Xs_test, ys_train, ys_test = (

        train_test_split(

            df[future_features],

            df[
                "risk_target"
            ],

            test_size=0.20,

            random_state=42

        )

    )


    risk_score_model = make_pipeline(

        RandomForestRegressor(

            n_estimators=220,

            max_depth=14,

            min_samples_leaf=3,

            random_state=42,

            n_jobs=-1

        ),

        [

            "condition",

            "age",

            "population",

            "cost",

            "status_new",

            "horizon"

        ],

        [

            "type"

        ]

    )


    risk_score_model.fit(

        Xs_train,

        ys_train

    )


    risk_score_pred = (

        risk_score_model.predict(

            Xs_test

        )

    )


    # =====================================================
    # ADVANCED XAI
    # PERMUTATION FEATURE IMPORTANCE
    # =====================================================

    permutation_importance_data = {}


    xai_models = [

        (

            "Priority",

            priority_model,

            Xp_test,

            yp_test

        ),

        (

            "Demand",

            demand_model,

            Xd_test,

            yd_test

        ),

        (

            "Condition",

            condition_model,

            Xc_test,

            yc_test

        ),

        (

            "Risk",

            risk_score_model,

            Xs_test,

            ys_test

        )

    ]


    for (

        model_name,

        model,

        X_test,

        y_test

    ) in xai_models:

        result = permutation_importance(

            model,

            X_test,

            y_test,

            n_repeats=5,

            random_state=42,

            n_jobs=-1

        )


        permutation_importance_data[
            model_name
        ] = {

            feature:
                round(
                    float(
                        value
                    ),
                    6
                )

            for feature, value

            in zip(

                X_test.columns,

                result.importances_mean

            )

        }


    # =====================================================
    # MODEL METRICS
    # =====================================================

    metrics = {

        "priority_r2":
            round(

                float(

                    r2_score(

                        yp_test,

                        priority_pred

                    )

                ),

                3

            ),

        "risk_accuracy":
            round(

                float(

                    accuracy_score(

                        yr_test,

                        risk_pred

                    )

                ),

                3

            ),

        "demand_r2":
            round(

                float(

                    r2_score(

                        yd_test,

                        demand_pred

                    )

                ),

                3

            ),

        "condition_r2":
            round(

                float(

                    r2_score(

                        yc_test,

                        condition_pred

                    )

                ),

                3

            ),

        "risk_score_r2":
            round(

                float(

                    r2_score(

                        ys_test,

                        risk_score_pred

                    )

                ),

                3

            ),

        "demand_mae":
            round(

                float(

                    mean_absolute_error(

                        yd_test,

                        demand_pred

                    )

                ),

                2

            ),

        "condition_mae":
            round(

                float(

                    mean_absolute_error(

                        yc_test,

                        condition_pred

                    )

                ),

                2

            )

    }


    bundle = {

        "priority_model":
            priority_model,

        "risk_model":
            risk_model,

        "demand_model":
            demand_model,

        "condition_model":
            condition_model,

        "risk_score_model":
            risk_score_model,

        "metrics":
            metrics,

        "permutation_importance":
            permutation_importance_data,

        "model_version":
            MODEL_VERSION

    }


    joblib.dump(

        bundle,

        MODEL_PATH

    )


    return bundle


# =========================================================
# LOAD OR TRAIN
# =========================================================

def load_or_train():

    if os.path.exists(
        MODEL_PATH
    ):

        try:

            bundle = joblib.load(

                MODEL_PATH

            )


            # Force retraining when the old model bundle
            # does not contain the new AI/XAI components.

            if (

                bundle.get(
                    "model_version"
                )
                == MODEL_VERSION

                and

                "risk_score_model"
                in bundle

                and

                "permutation_importance"
                in bundle

            ):

                return bundle

        except Exception:

            pass


    return train_models()


# =========================================================
# READABLE FEATURE NAMES
# =========================================================

def readable_feature(
    feature
):

    mapping = {

        "condition":
            "Infrastructure Condition",

        "age":
            "Infrastructure Age",

        "population":
            "Population Served",

        "cost":
            "Estimated Cost",

        "status_new":
            "Project Status",

        "horizon":
            "Prediction Horizon",

        "type":
            "Infrastructure Type"

    }


    return mapping.get(

        feature,

        feature

    )


# =========================================================
# GLOBAL XAI
# =========================================================

def global_xai_importance(
    bundle,
    top_n=8
):

    permutation = bundle.get(

        "permutation_importance",

        {}

    )


    model_names = [

        "Priority",

        "Demand",

        "Condition",

        "Risk"

    ]


    combined = {}


    for model_name in model_names:

        values = permutation.get(

            model_name,

            {}

        )


        for feature, value in values.items():

            combined[
                feature
            ] = (

                combined.get(
                    feature,
                    0.0
                )

                + max(
                    0.0,
                    float(value)
                )

            )


    if not combined:

        return []


    total = (

        sum(
            combined.values()
        )

        or 1.0

    )


    ranked = sorted(

        combined.items(),

        key=lambda item:
            item[1],

        reverse=True

    )[:top_n]


    return [

        {

            "feature":
                readable_feature(
                    feature
                ),

            "importance":
                round(

                    value
                    / total
                    * 100,

                    1

                )

        }

        for feature, value
        in ranked

    ]


# =========================================================
# LOCAL MODEL-AGNOSTIC XAI
# =========================================================

def local_feature_contributions(
    model,
    row,
    reference_values
):

    """Local model-agnostic sensitivity explanation.

    Each feature is replaced by a neutral reference value.
    The change in model prediction shows how strongly that
    feature influences the individual project prediction.
    """

    base_df = pd.DataFrame([

        row

    ])


    base_prediction = float(

        model.predict(
            base_df
        )[0]

    )


    results = []


    for feature, reference in (

        reference_values.items()

    ):

        if feature not in row:

            continue


        changed = dict(
            row
        )


        changed[
            feature
        ] = reference


        changed_df = pd.DataFrame([

            changed

        ])


        changed_prediction = float(

            model.predict(
                changed_df
            )[0]

        )


        effect = (

            base_prediction
            - changed_prediction

        )


        if effect > 0:

            direction = "increases"

        elif effect < 0:

            direction = "decreases"

        else:

            direction = "neutral"


        results.append({

            "feature":
                readable_feature(
                    feature
                ),

            "effect":
                round(
                    float(effect),
                    3
                ),

            "direction":
                direction

        })


    results.sort(

        key=lambda item:

            abs(
                item["effect"]
            ),

        reverse=True

    )


    return results


# =========================================================
# MODEL-SPECIFIC XAI INFORMATION
# =========================================================

def model_xai_summary(
    bundle
):

    return {

        "priority":
            bundle.get(
                "permutation_importance",
                {}
            ).get(
                "Priority",
                {}
            ),

        "demand":
            bundle.get(
                "permutation_importance",
                {}
            ).get(
                "Demand",
                {}
            ),

        "condition":
            bundle.get(
                "permutation_importance",
                {}
            ).get(
                "Condition",
                {}
            ),

        "risk":
            bundle.get(
                "permutation_importance",
                {}
            ).get(
                "Risk",
                {}
            )

    }