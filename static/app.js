let projectList = [];
let currentData = [];
let selectedProjectIndex = 0;

const $ = id => document.getElementById(id);

const num = (value, fallback = 0) => {
    const n = Number(value);
    return Number.isFinite(n) ? n : fallback;
};

const text = (id, value) => {
    const element = $(id);

    if (element) {
        element.textContent =
            value === null || value === undefined
                ? ""
                : value;
    }
};

const fmt = value =>
    num(value).toLocaleString("en-IN");

const esc = value =>
    String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");


/* ============================================================
   COLOUR / LEVEL HELPERS
   ============================================================ */

function levelClass(value) {

    const x = String(value ?? "")
        .trim()
        .toLowerCase()
        .replace(/\s+/g, "-");

    if (
        x === "high" ||
        x === "critical" ||
        x === "implement-now"
    ) {
        return "high";
    }

    if (
        x === "medium" ||
        x === "monitor"
    ) {
        return "medium";
    }

    if (
        x === "low" ||
        x === "delay"
    ) {
        return "low";
    }

    if (
        x === "good" ||
        x === "fair" ||
        x === "poor" ||
        x === "increasing" ||
        x === "decreasing" ||
        x === "stable"
    ) {
        return x;
    }

    return "";
}


function getLevelClass(value) {
    return levelClass(value);
}


function applyClass(id, className) {

    const element = $(id);

    if (!element) {
        return;
    }

    element.classList.remove(
        "low",
        "medium",
        "high",
        "critical",
        "good",
        "fair",
        "poor",
        "increasing",
        "decreasing",
        "stable",
        "implement-now",
        "monitor",
        "delay"
    );

    if (className) {
        element.classList.add(
            levelClass(className)
        );
    }
}


/* ============================================================
   PAGE NAVIGATION
   ============================================================ */

function showPage(pageId, button) {

    document.querySelectorAll(".page").forEach(
        page => {

            page.classList.remove("active");

            /*
             * The HTML contains inline display styles.
             * Therefore JavaScript must explicitly control
             * display here.
             */
            page.style.display = "none";

        }
    );

    const page = $(pageId);

    if (!page) {
        return;
    }

    page.classList.add("active");
    page.style.display = "block";

    document.querySelectorAll(".nav-button").forEach(
        navButton => {
            navButton.classList.remove("active");
        }
    );

    const activeButton =
        button ||
        document.querySelector(
            `.nav-button[data-page="${pageId}"]`
        );

    if (activeButton) {
        activeButton.classList.add("active");
    }

    const titles = {

        dataPage:
            "Municipal Infrastructure Data",

        predictionPage:
            "Future Demand & Condition Prediction",

        riskPage:
            "AI Risk Assessment",

        priorityPage:
            "Priority Evolution Engine",

        consequencePage:
            "Decision Consequence Analysis",

        dashboardPage:
            "Final Decision Dashboard"

    };

    text(
        "pageTitle",
        titles[pageId] ||
        "Municipal Infrastructure AI"
    );

    window.scrollTo({
        top: 0,
        behavior: "auto"
    });
}


/* ============================================================
   FORM ERROR
   ============================================================ */

function formError(message) {

    const element = $("formError");

    if (!element) {
        return;
    }

    element.textContent =
        message || "";

    element.style.display =
        message ? "block" : "none";
}


/* ============================================================
   ADD PROJECT
   ============================================================ */

function addProject() {

    const project = {

        name:
            $("name")?.value.trim() || "",

        type:
            $("type")?.value || "Other",

        status:
            $("status")?.value || "",

        location:
            $("location")?.value.trim() || "",

        condition:
            $("condition")?.value ?? 55,

        age:
            $("age")?.value ?? 15,

        population:
            $("population")?.value ?? 12000,

        cost:
            $("cost")?.value ?? 8

    };


    formError("");


    if (!project.name) {

        formError(
            "Please enter the infrastructure name."
        );

        return;
    }


    if (!project.status) {

        formError(
            "Please select the infrastructure status."
        );

        return;
    }


    if (!project.location) {

        formError(
            "Please enter the location."
        );

        return;
    }


    if (
        project.status === "New or Proposed" ||
        project.status === "New"
    ) {

        project.condition = 100;
        project.age = 0;

    }


    projectList.push(
        project
    );


    displayProjectList();

    clearProjectForm();

    updateAnalysisButton();
}


/* ============================================================
   CLEAR FORM
   ============================================================ */

function clearProjectForm() {

    if ($("name")) {
        $("name").value = "";
    }

    if ($("location")) {
        $("location").value = "";
    }

    if ($("condition")) {
        $("condition").value = 55;
    }

    if ($("age")) {
        $("age").value = 15;
    }

    if ($("population")) {
        $("population").value = 12000;
    }

    if ($("cost")) {
        $("cost").value = 8;
    }

    if ($("status")) {
        $("status").value = "";
    }

    updateNewProjectFields();
}


/* ============================================================
   PROJECT LIST
   ============================================================ */

function displayProjectList() {

    const container =
        $("projectList");

    if (!container) {
        return;
    }


    if (!projectList.length) {

        container.innerHTML =
            `<p class="empty-message">
                No projects added yet.
            </p>`;

        return;
    }


    container.innerHTML =
        projectList.map(
            (project, index) => `

                <div class="project-item">

                    <div>

                        <strong>
                            ${index + 1}.
                            ${esc(project.name)}
                        </strong>

                        <br>

                        <small>
                            ${esc(project.type)}
                            |
                            ${esc(project.location)}
                        </small>

                        <br>

                        <small>
                            Condition:
                            ${esc(project.condition)}%
                            |
                            Population:
                            ${fmt(project.population)}
                        </small>

                    </div>

                    <button
                        type="button"
                        class="secondary"
                        onclick="removeProject(${index})"
                    >
                        Remove
                    </button>

                </div>

            `
        )
        .join("");
}


function removeProject(index) {

    if (
        index < 0 ||
        index >= projectList.length
    ) {
        return;
    }

    projectList.splice(
        index,
        1
    );

    displayProjectList();

    updateAnalysisButton();
}


/* ============================================================
   ANALYSIS BUTTON
   ============================================================ */

function updateAnalysisButton() {

    const button =
        $("runAnalysisButton");

    if (!button) {
        return;
    }

    button.disabled =
        projectList.length === 0;

    if (!projectList.length) {

        button.textContent =
            "RUN AI ANALYSIS";

    } else {

        button.textContent =
            `RUN AI ANALYSIS (${projectList.length} PROJECT${
                projectList.length === 1
                    ? ""
                    : "S"
            })`;

    }
}


/* ============================================================
   RUN AI ANALYSIS
   ============================================================ */

async function analyzeAllProjects() {

    if (!projectList.length) {

        formError(
            "Please add at least one infrastructure project."
        );

        return;
    }


    const button =
        $("runAnalysisButton");


    if (button) {

        button.disabled = true;
        button.textContent = "ANALYZING...";

    }


    try {

        const response =
            await fetch(
                "/api/analyze-multiple",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify({
                            projects:
                                projectList
                        })
                }
            );


        const data =
            await response.json();


        if (
            !response.ok ||
            data.error
        ) {

            throw new Error(
                data.error ||
                "Server returned an error."
            );

        }


        if (
            !Array.isArray(data) ||
            !data.length
        ) {

            throw new Error(
                "No analysis results were returned."
            );

        }


        currentData =
            data;

        selectedProjectIndex =
            0;


        populateProjectSelectors();

        displayResults();

        showPage(
            "dashboardPage"
        );

    }

    catch (error) {

        console.error(
            "Analysis error:",
            error
        );

        alert(
            error.message ||
            "Unable to connect to the Flask server."
        );

    }

    finally {

        updateAnalysisButton();

    }
}


/* ============================================================
   PROJECT SELECTORS
   ============================================================ */

function populateProjectSelectors() {

    const ids = [

        "predictionProjectSelector",
        "riskProjectSelector",
        "priorityProjectSelector",
        "consequenceProjectSelector",
        "dashProject"

    ];


    ids.forEach(
        id => {

            const selector =
                $(id);

            if (!selector) {
                return;
            }


            selector.innerHTML =
                currentData.map(
                    (project, index) => `

                        <option value="${index}">
                            ${esc(
                                project.name ||
                                `Project ${index + 1}`
                            )}
                        </option>

                    `
                ).join("");


            selector.value =
                String(
                    selectedProjectIndex
                );

        }
    );
}


function synchronizeSelectors() {

    [
        "predictionProjectSelector",
        "riskProjectSelector",
        "priorityProjectSelector",
        "consequenceProjectSelector",
        "dashProject"

    ].forEach(
        id => {

            if ($(id)) {

                $(id).value =
                    String(
                        selectedProjectIndex
                    );

            }

        }
    );
}


function changeSelectedProject(value) {

    const index =
        parseInt(
            value,
            10
        );


    if (
        !Number.isInteger(index) ||
        index < 0 ||
        index >= currentData.length
    ) {
        return;
    }


    selectedProjectIndex =
        index;


    synchronizeSelectors();

    displayResults();
}


/* ============================================================
   SELECTED PROJECT
   ============================================================ */

function selectedProject() {

    return (
        currentData[
            selectedProjectIndex
        ] ||
        null
    );
}


/* ============================================================
   PROJECT INFORMATION
   ============================================================ */

function updateProjectInformation() {

    const project =
        selectedProject();

    if (!project) {
        return;
    }


    const html = `

        <strong>
            ${esc(project.name)}
        </strong>

        &nbsp; | &nbsp;

        ${esc(project.type)}

        &nbsp; | &nbsp;

        ${esc(project.location)}

    `;


    [
        "predictionProjectInfo",
        "riskProjectInfo",
        "priorityProjectInfo",
        "consequenceProjectInfo"

    ].forEach(
        id => {

            const element =
                $(id);

            if (element) {
                element.innerHTML =
                    html;
            }

        }
    );
}


/* ============================================================
   LABEL FUNCTIONS
   ============================================================ */

function conditionLabel(value) {

    const condition =
        num(value);

    if (condition >= 75) {
        return "Good";
    }

    if (condition >= 50) {
        return "Fair";
    }

    return "Poor";
}


function demandLabel(
    current,
    future
) {

    const difference =
        num(future) -
        num(current);

    if (difference >= 10) {
        return "Increasing";
    }

    if (difference <= -10) {
        return "Decreasing";
    }

    return "Stable";
}


function simplePriorityLabel(value) {

    const priority =
        num(value);

    if (priority >= 70) {
        return "HIGH";
    }

    if (priority >= 40) {
        return "MEDIUM";
    }

    return "LOW";
}


/*
 * IMPORTANT:
 * Risk Level is derived from the SAME risk score.
 */

function simpleRiskLabel(data) {

    const risk =
        num(
            data?.riskScore !== undefined
                ? data.riskScore
                : data?.risk
        );


    if (risk >= 6.7) {
        return "HIGH";
    }

    if (risk >= 3.4) {
        return "MEDIUM";
    }

    return "LOW";
}


/* ============================================================
   FUTURE PREDICTION
   ============================================================ */

function displayPrediction() {

    const project =
        selectedProject();

    if (!project) {
        return;
    }


    const currentCondition =
        conditionLabel(
            project.condition
        );


    const futureCondition =
        conditionLabel(
            project.futureCondition
        );


    const demand =
        demandLabel(
            project.currentDemand,
            project.futureDemand
        );


    text(
        "currentCondition",
        currentCondition
    );

    text(
        "futureCondition",
        futureCondition
    );

    text(
        "currentDemand",
        demand
    );

    text(
        "futureDemand",
        demand
    );


    text(
        "currentPopulation",
        fmt(
            project.currentPopulation
        )
    );


    text(
        "futurePopulation",
        fmt(
            project.futurePopulation
        )
    );


    text(
        "populationServed",
        fmt(
            project.populationServed
        )
    );


    applyClass(
        "currentCondition",
        currentCondition
    );

    applyClass(
        "futureCondition",
        futureCondition
    );

    applyClass(
        "currentDemand",
        demand
    );

    applyClass(
        "futureDemand",
        demand
    );


    text(
        "predictionExplanation",
        `${project.name} is expected to have ` +
        `${demand.toLowerCase()} demand over the next few years. ` +
        `Its future condition is expected to be ` +
        `${futureCondition.toLowerCase()}.`
    );


    const table =
        $("predictionTable");


    if (!table) {
        return;
    }


    const years = [
        "1",
        "3",
        "5"
    ];


    table.innerHTML =
        years.map(
            year => {

                const prediction =
                    project.futurePredictions?.[year];


                if (!prediction) {
                    return "";
                }


                return `

                    <tr>

                        <td>
                            ${year}
                            Year${year === "1" ? "" : "s"}
                        </td>

                        <td>
                            ${Math.round(
                                num(
                                    prediction.demand
                                )
                            )}%
                        </td>

                        <td>
                            ${Math.round(
                                num(
                                    prediction.condition
                                )
                            )}%
                        </td>

                    </tr>

                `;

            }
        )
        .join("");
}


/* ============================================================
   RISK ASSESSMENT
   ============================================================ */

function displayRisk() {

    const project =
        selectedProject();

    if (!project) {
        return;
    }


    /*
     * ONE authoritative value.
     */
    const riskScore =
        num(
            project.riskScore !== undefined
                ? project.riskScore
                : project.risk
        );


    const riskLevel =
        simpleRiskLabel({
            riskScore:
                riskScore
        });


    text(
        "riskLabel",
        riskLevel
    );


    text(
        "riskScore",
        `${riskScore.toFixed(1)} / 10`
    );


    applyClass(
        "riskLabel",
        riskLevel
    );


    const factors =
        $("riskFactors");


    if (factors) {

        factors.innerHTML =
            Object.entries(
                project.riskFactors || {}
            )
            .map(
                ([name, value]) => `

                    <div class="factor">

                        <span>
                            ${esc(name)}
                        </span>

                        <strong>
                            ${num(value)}%
                        </strong>

                    </div>

                `
            )
            .join("");

    }


    let explanation =
        `${project.name} has a ` +
        `${riskLevel.toLowerCase()} risk level. `;


    if (
        num(project.futureDemand) >
        num(project.currentDemand)
    ) {

        explanation +=
            "Future demand is expected to increase. ";

    }


    if (
        num(project.futureCondition) <
        num(project.condition)
    ) {

        explanation +=
            "Infrastructure condition is expected to decline. ";

    }


    if (
        num(project.age) >= 15
    ) {

        explanation +=
            "Its age also contributes to the assessment.";

    }


    text(
        "riskExplanation",
        explanation
    );
}


/* ============================================================
   PRIORITY TIMELINE
   ============================================================ */

function displayPriority() {

    const project =
        selectedProject();

    const timeline =
        $("timeline");


    if (
        !project ||
        !timeline
    ) {
        return;
    }


    const stages = [

        {
            key: "0",
            name: "Current"
        },

        {
            key: "1",
            name: "1 Year"
        },

        {
            key: "3",
            name: "3 Years"
        },

        {
            key: "5",
            name: "5 Years"
        }

    ];


    const priorities =
        project.priorities || {};


    let html = "";


    stages.forEach(
        (stage, index) => {

            const score =
                Math.round(
                    num(
                        priorities[
                            stage.key
                        ] !== undefined
                            ? priorities[
                                stage.key
                            ]
                            : project.priority
                    )
                );


            const label =
                String(
                    project.priorityLabels?.[
                        stage.key
                    ] ||
                    simplePriorityLabel(
                        score
                    )
                ).toUpperCase();


            const previousScore =
                index > 0
                    ? Math.round(
                        num(
                            priorities[
                                stages[
                                    index - 1
                                ].key
                            ]
                        )
                    )
                    : score;


            const difference =
                score -
                previousScore;


            const change =
                index === 0
                    ? `<div class="change">&nbsp;</div>`
                    : `
                        <div class="change ${
                            difference >= 0
                                ? "increase"
                                : "decrease"
                        }">
                            ${
                                difference >= 0
                                    ? "+"
                                    : ""
                            }${difference} points
                        </div>
                    `;


            if (index > 0) {

                html += `

                    <div
                        class="timeline-arrow"
                        aria-hidden="true"
                    >
                        →
                    </div>

                `;

            }


            html += `

                <div class="stage">

                    <div class="year">
                        ${esc(stage.name)}
                    </div>

                    ${change}

                    <div
                        class="score ${levelClass(label)}"
                    >
                        ${score.toFixed(1)}
                    </div>

                    <div class="label">

                        <span
                            class="badge ${levelClass(label)}"
                        >
                            ${esc(label)}
                        </span>

                    </div>

                </div>

            `;

        }
    );


    timeline.innerHTML =
        html;
}


/* ============================================================
   DECISION CONSEQUENCES
   ============================================================ */

function displayConsequence() {

    const project =
        selectedProject();

    const container =
        $("consequenceContent");


    if (
        !project ||
        !container
    ) {
        return;
    }


    const consequence =
        project.consequence;


    if (!consequence) {

        container.innerHTML =
            "<p>Decision analysis is unavailable.</p>";

        return;
    }


    const action =
        String(
            consequence.recommendation ||
            project.action ||
            "MONITOR"
        ).toUpperCase();


    container.innerHTML = `

        <h3>
            Recommended Decision
        </h3>

        <div
            class="recommendation ${levelClass(action)}"
        >

            <strong>
                ${esc(action)}
            </strong>

            <p>
                The recommendation is based on
                the AI analysis of priority, risk
                and future infrastructure conditions.
            </p>

        </div>


        <details class="technical-details">

            <summary>
                View detailed comparison
            </summary>

            <table>

                <tr>

                    <th>
                        Factor
                    </th>

                    <th>
                        Implement Now
                    </th>

                    <th>
                        Delay
                    </th>

                </tr>

                <tr>

                    <td>
                        Cost
                    </td>

                    <td>
                        ₹${num(
                            consequence.nowCost
                        ).toFixed(1)}
                    </td>

                    <td>
                        ₹${num(
                            consequence.delayCost
                        ).toFixed(1)}
                    </td>

                </tr>

                <tr>

                    <td>
                        Condition
                    </td>

                    <td>
                        ${num(
                            consequence.nowCondition
                        )}%
                    </td>

                    <td>
                        ${num(
                            consequence.delayCondition
                        )}%
                    </td>

                </tr>

                <tr>

                    <td>
                        Risk
                    </td>

                    <td>
                        ${num(
                            consequence.nowRisk
                        ).toFixed(1)}/10
                    </td>

                    <td>
                        ${num(
                            consequence.delayRisk
                        ).toFixed(1)}/10
                    </td>

                </tr>

            </table>

        </details>

    `;
}


/* ============================================================
   FINAL DASHBOARD
   ============================================================ */

function displayDashboard() {

    const project =
        selectedProject();

    if (!project) {
        return;
    }


    const priority =
        simplePriorityLabel(
            project.priority
        );


    const risk =
        simpleRiskLabel(
            project
        );


    const action =
        String(
            project.action ||
            "MONITOR"
        ).toUpperCase();


    text(
        "dashProjectName",
        project.name
    );


    if ($("dashProject")) {

        $("dashProject").value =
            String(
                selectedProjectIndex
            );

    }


    text(
        "dashPriority",
        priority
    );


    text(
        "dashRisk",
        risk
    );


    text(
        "dashAction",
        action
    );


    applyClass(
        "dashPriority",
        priority
    );


    applyClass(
        "dashRisk",
        risk
    );


    applyClass(
        "dashAction",
        action
    );


    text(
        "dashExplanation",
        `${project.name} has a ` +
        `${priority.toLowerCase()} priority and ` +
        `${risk.toLowerCase()} risk. ` +
        `Therefore, the recommended action is ${action}.`
    );


    displaySimpleDecisionReasons(
        project,
        priority,
        risk,
        action
    );


    displayTechnicalDashboard(
        project
    );


    loadModelMetrics();
}


/* ============================================================
   SIMPLE DECISION REASONS
   ============================================================ */

function displaySimpleDecisionReasons(
    project,
    priority,
    risk,
    action
) {

    const container =
        $("simpleDecisionReasons");


    if (!container) {
        return;
    }


    const reasons = [];


    if (priority === "HIGH") {

        reasons.push(
            "High infrastructure priority"
        );

    }

    else if (priority === "MEDIUM") {

        reasons.push(
            "Moderate infrastructure priority"
        );

    }

    else {

        reasons.push(
            "Lower immediate priority"
        );

    }


    if (risk !== "LOW") {

        reasons.push(
            `${risk.charAt(0)}${risk
                .slice(1)
                .toLowerCase()} infrastructure risk`
        );

    }


    if (
        num(project.futureDemand) >
        num(project.currentDemand)
    ) {

        reasons.push(
            "Future demand is increasing"
        );

    }


    if (
        num(project.futureCondition) <
        num(project.condition)
    ) {

        reasons.push(
            "Infrastructure condition may decline"
        );

    }


    if (
        num(project.age) >= 15
    ) {

        reasons.push(
            "Infrastructure age adds pressure"
        );

    }


    container.innerHTML = `

        <ul>

            ${reasons.map(
                reason => `
                    <li>
                        ${esc(reason)}
                    </li>
                `
            ).join("")}

        </ul>

    `;
}


/* ============================================================
   TECHNICAL DASHBOARD
   ============================================================ */

function displayTechnicalDashboard(project) {

    const optimization =
        project.optimization;


    const optimizationElement =
        $("optimizationDetails");


    if (
        optimizationElement &&
        optimization
    ) {

        let html = `

            <div class="factor">

                <span>
                    Optimization Score
                </span>

                <strong>
                    ${num(
                        optimization.score
                    ).toFixed(1)}/100
                </strong>

            </div>

        `;


        if (optimization.weights) {

            html += `

                <details class="technical-details">

                    <summary>
                        View optimization details
                    </summary>

                    <table>

                        <tr>

                            <th>
                                Objective
                            </th>

                            <th>
                                Weight
                            </th>

                            <th>
                                Value
                            </th>

                        </tr>

                        ${Object.keys(
                            optimization.weights
                        )
                        .map(
                            key => `

                                <tr>

                                    <td>
                                        ${esc(key)}
                                    </td>

                                    <td>
                                        ${num(
                                            optimization.weights[
                                                key
                                            ]
                                        )}%
                                    </td>

                                    <td>
                                        ${esc(
                                            optimization.components?.[
                                                key
                                            ] ??
                                            "—"
                                        )}
                                    </td>

                                </tr>

                            `
                        )
                        .join("")}

                    </table>

                </details>

            `;

        }


        optimizationElement.innerHTML =
            html;

    }


    const featureElement =
        $("featureImportance");


    if (!featureElement) {
        return;
    }


    if (
        Array.isArray(
            project.featureImportance
        ) &&
        project.featureImportance.length
    ) {

        featureElement.innerHTML =
            project.featureImportance
                .map(
                    item => `

                        <div class="factor">

                            <span>
                                ${esc(
                                    item.feature
                                )}
                            </span>

                            <strong>
                                ${num(
                                    item.importance
                                )}%
                            </strong>

                        </div>

                    `
                )
                .join("");

    }

    else {

        featureElement.innerHTML =
            "<p>Feature importance is unavailable.</p>";

    }
}


/* ============================================================
   MODEL METRICS
   ============================================================ */

async function loadModelMetrics() {

    const container =
        $("modelMetrics");


    if (!container) {
        return;
    }


    try {

        const response =
            await fetch(
                "/api/model-info"
            );


        if (!response.ok) {
            throw new Error(
                "Unable to load model information."
            );
        }


        const info =
            await response.json();


        const metrics =
            info.metrics || {};


        container.innerHTML = `

            <div class="factor">

                <span>
                    Priority Prediction R²
                </span>

                <strong>
                    ${metrics.priority_r2 ?? "—"}
                </strong>

            </div>

            <div class="factor">

                <span>
                    Risk Accuracy
                </span>

                <strong>
                    ${metrics.risk_accuracy ?? "—"}
                </strong>

            </div>

            <div class="factor">

                <span>
                    Future Demand R²
                </span>

                <strong>
                    ${metrics.demand_r2 ?? "—"}
                </strong>

            </div>

            <div class="factor">

                <span>
                    Future Condition R²
                </span>

                <strong>
                    ${metrics.condition_r2 ?? "—"}
                </strong>

            </div>

        `;

    }

    catch (error) {

        console.error(
            "Model metrics error:",
            error
        );

        container.innerHTML =
            "<p>Model metrics could not be loaded.</p>";

    }
}


/* ============================================================
   PROJECT PRIORITY RANKING
   ============================================================ */

function displayRanking() {

    const container =
        $("rankingList");


    if (!container) {
        return;
    }


    if (!currentData.length) {

        container.innerHTML =
            "<p>No analyzed projects available.</p>";

        return;
    }


    /*
     * Keep original indexes so clicking a ranking
     * row selects the correct project.
     */

    const sorted =
        currentData
            .map(
                (project, index) => ({
                    project,
                    index
                })
            )
            .sort(
                (a, b) =>
                    num(
                        b.project.priority
                    ) -
                    num(
                        a.project.priority
                    )
            );


    container.innerHTML =
        sorted
            .map(
                (item, rank) => {

                    const project =
                        item.project;


                    const priority =
                        num(
                            project.priority
                        );


                    const risk =
                        simpleRiskLabel(
                            project
                        );


                    const action =
                        String(
                            project.action ||
                            "MONITOR"
                        ).toUpperCase();


                    return `

                        <div
                            class="ranking-item"
                            data-index="${item.index}"
                        >

                            <div class="ranking-rank">

                                ${rank + 1}

                            </div>


                            <div class="ranking-project">

                                <strong>
                                    ${esc(
                                        project.name
                                    )}
                                </strong>

                                <span>
                                    Priority:
                                    ${priority.toFixed(1)}
                                </span>

                            </div>


                            <div
                                class="ranking-risk ${levelClass(risk)}"
                            >

                                ${esc(risk)}

                            </div>


                            <div
                                class="ranking-action ${levelClass(action)}"
                            >

                                ${esc(action)}

                            </div>

                        </div>

                    `;

                }
            )
            .join("");


    container
        .querySelectorAll(
            ".ranking-item"
        )
        .forEach(
            row => {

                row.addEventListener(
                    "click",
                    () => {

                        const index =
                            Number(
                                row.dataset.index
                            );


                        if (
                            !Number.isInteger(index) ||
                            index < 0 ||
                            index >= currentData.length
                        ) {
                            return;
                        }


                        selectedProjectIndex =
                            index;


                        synchronizeSelectors();

                        displayResults();

                        showPage(
                            "dashboardPage"
                        );

                    }
                );

            }
        );
}


/* ============================================================
   STATUS
   ============================================================ */

function updateNewProjectFields() {

    const status =
        $("status");

    const condition =
        $("condition");

    const age =
        $("age");


    if (
        !status ||
        !condition ||
        !age
    ) {
        return;
    }


    const isNew =
        status.value ===
            "New or Proposed" ||
        status.value ===
            "New";


    if (isNew) {

        condition.value =
            100;

        age.value =
            0;

        condition.disabled =
            true;

        age.disabled =
            true;

    }

    else {

        condition.disabled =
            false;

        age.disabled =
            false;

    }
}


/* ============================================================
   ADVANCED DECISION INTELLIGENCE
   ============================================================ */

function setAdvancedMessage(
    id,
    html
) {

    const element =
        $(id);

    if (element) {
        element.innerHTML =
            html;
    }
}


function selectedProjectForAdvanced() {
    return selectedProject();
}


function displayAdvancedDecisionIntelligence() {

    if (!currentData.length) {
        return;
    }


    setAdvancedMessage(
        "whatIfResult",
        "Run a scenario to compare intervention with delay."
    );


    setAdvancedMessage(
        "budgetResult",
        "Enter a budget to select the strongest project combination."
    );


    setAdvancedMessage(
        "futureStateResult",
        "Simulate the combined condition, demand and risk of the analyzed infrastructure portfolio."
    );


    setAdvancedMessage(
        "interventionResult",
        "Compare the selected project's projected outcome with and without intervention."
    );


    setAdvancedMessage(
        "dependencyResult",
        "Identify location-based project sequencing requirements."
    );
}


async function postAdvanced(
    endpoint,
    payload
) {

    const response =
        await fetch(
            endpoint,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify(
                        payload
                    )
            }
        );


    const result =
        await response.json();


    if (
        !response.ok ||
        result.error
    ) {

        throw new Error(
            result.error ||
            "Advanced analysis failed."
        );

    }


    return result;
}


/* ============================================================
   WHAT-IF
   ============================================================ */

async function runWhatIfScenario() {

    const project =
        selectedProjectForAdvanced();


    if (!project) {
        return;
    }


    const horizon =
        Number(
            $("whatIfHorizon")?.value ||
            3
        );


    setAdvancedMessage(
        "whatIfResult",
        "Running scenario analysis..."
    );


    try {

        const result =
            await postAdvanced(
                "/api/advanced/what-if",
                {
                    project,
                    horizon
                }
            );


        const implemented =
            result.implemented;


        const delayed =
            result.baseline;


        setAdvancedMessage(
            "whatIfResult",

            `

            <strong>
                ${esc(project.name)}
            </strong>

            — ${horizon} Year Scenario

            <table>

                <tr>
                    <th>Indicator</th>
                    <th>Implement Now</th>
                    <th>Delay</th>
                </tr>

                <tr>
                    <td>Condition</td>
                    <td>${implemented.condition}%</td>
                    <td>${delayed.condition}%</td>
                </tr>

                <tr>
                    <td>Demand</td>
                    <td>${implemented.demand}%</td>
                    <td>${delayed.demand}%</td>
                </tr>

                <tr>
                    <td>Risk</td>
                    <td>${implemented.risk}/10</td>
                    <td>${delayed.risk}/10</td>
                </tr>

                <tr>
                    <td>Priority</td>
                    <td>${implemented.priority}</td>
                    <td>${delayed.priority}</td>
                </tr>

            </table>

            <p class="advanced-good">

                <strong>
                    Decision:
                </strong>

                ${esc(
                    result.recommendation
                )}

            </p>

            `
        );

    }

    catch (error) {

        setAdvancedMessage(
            "whatIfResult",
            esc(error.message)
        );

    }
}


/* ============================================================
   BUDGET OPTIMIZATION
   ============================================================ */

async function runBudgetOptimization() {

    if (!currentData.length) {
        return;
    }


    const budget =
        num(
            $("budgetInput")?.value
        );


    if (budget <= 0) {

        setAdvancedMessage(
            "budgetResult",
            "Please enter a valid available budget."
        );

        return;
    }


    setAdvancedMessage(
        "budgetResult",
        "Optimizing the project portfolio..."
    );


    try {

        const result =
            await postAdvanced(
                "/api/advanced/budget",
                {
                    projects:
                        currentData,

                    budget:
                        budget
                }
            );


        const selected =
            result.selected || [];


        const selectedHTML =
            selected.length

                ? `

                    <ul class="advanced-list">

                        ${selected.map(
                            name => `
                                <li>
                                    ${esc(name)}
                                </li>
                            `
                        ).join("")}

                    </ul>

                `

                : " No project combination fits the available budget.";


        setAdvancedMessage(
            "budgetResult",

            `

            <strong>
                Available Budget:
            </strong>

            ${num(
                result.budget
            ).toFixed(1)}

            <br>

            <strong>
                Selected Projects:
            </strong>

            ${selectedHTML}

            <strong>
                Total Cost:
            </strong>

            ${num(
                result.totalCost
            ).toFixed(1)}

            <br>

            <strong>
                Remaining Budget:
            </strong>

            ${num(
                result.remainingBudget
            ).toFixed(1)}

            <p class="advanced-good">

                Method:
                ${esc(
                    result.method
                )}

            </p>

            `
        );

    }

    catch (error) {

        setAdvancedMessage(
            "budgetResult",
            esc(error.message)
        );

    }
}


/* ============================================================
   FUTURE STATE / DIGITAL TWIN
   ============================================================ */

async function runFutureStateSimulation() {

    if (!currentData.length) {
        return;
    }


    setAdvancedMessage(
        "futureStateResult",
        "Simulating future municipal state..."
    );


    try {

        const result =
            await postAdvanced(
                "/api/advanced/future-state",
                {
                    projects:
                        currentData
                }
            );


        const horizons =
            result.horizons ||
            [0, 1, 3, 5];


        const rows =
            horizons.map(
                horizon => {

                    const state =
                        result.states[
                            String(horizon)
                        ];


                    if (!state) {
                        return "";
                    }


                    return `

                        <tr>

                            <td>
                                ${
                                    horizon === 0
                                        ? "Current"
                                        : horizon +
                                            " Year" +
                                            (
                                                horizon === 1
                                                    ? ""
                                                    : "s"
                                            )
                                }
                            </td>

                            <td>
                                ${state.averageCondition}%
                            </td>

                            <td>
                                ${state.averageDemand}%
                            </td>

                            <td>
                                ${state.averageRisk}/10
                            </td>

                            <td>
                                ${state.highRiskAssets}
                            </td>

                            <td>
                                ${state.poorConditionAssets}
                            </td>

                        </tr>

                    `;

                }
            )
            .join("");


        setAdvancedMessage(
            "futureStateResult",

            `

            <table>

                <tr>

                    <th>Horizon</th>
                    <th>Avg Condition</th>
                    <th>Avg Demand</th>
                    <th>Avg Risk</th>
                    <th>High-Risk Assets</th>
                    <th>Poor-Condition Assets</th>

                </tr>

                ${rows}

            </table>

            <p class="advanced-good">

                This portfolio-level simulation acts as a
                data-driven future-state view of the municipality.

            </p>

            `
        );

    }

    catch (error) {

        setAdvancedMessage(
            "futureStateResult",
            esc(error.message)
        );

    }
}


/* ============================================================
   INTERVENTION IMPACT
   ============================================================ */

async function runInterventionImpact() {

    const project =
        selectedProjectForAdvanced();


    if (!project) {
        return;
    }


    setAdvancedMessage(
        "interventionResult",
        "Evaluating intervention impact..."
    );


    try {

        const result =
            await postAdvanced(
                "/api/advanced/intervention-impact",
                {
                    project
                }
            );


        const rows =
            ["1", "3", "5"]
                .map(
                    horizon => {

                        const impact =
                            result.impact[
                                horizon
                            ];


                        if (!impact) {
                            return "";
                        }


                        return `

                            <tr>

                                <td>
                                    ${horizon}
                                    Year${
                                        horizon === "1"
                                            ? ""
                                            : "s"
                                    }
                                </td>

                                <td>
                                    +${impact.conditionGain}%
                                </td>

                                <td>
                                    ${
                                        impact.riskReduction >= 0
                                            ? "-"
                                            : "+"
                                    }${
                                        Math.abs(
                                            impact.riskReduction
                                        ).toFixed(1)
                                    }
                                </td>

                                <td>
                                    ${
                                        impact.priorityReduction >= 0
                                            ? "-"
                                            : "+"
                                    }${
                                        Math.abs(
                                            impact.priorityReduction
                                        )
                                    }
                                </td>

                            </tr>

                        `;

                    }
                )
                .join("");


        setAdvancedMessage(
            "interventionResult",

            `

            <strong>
                ${esc(project.name)}
            </strong>

            <table>

                <tr>

                    <th>
                        Horizon
                    </th>

                    <th>
                        Condition Gain
                    </th>

                    <th>
                        Risk Change
                    </th>

                    <th>
                        Priority Change
                    </th>

                </tr>

                ${rows}

            </table>

            <p class="advanced-good">

                Positive condition gain and risk reduction
                indicate the expected benefit of early intervention.

            </p>

            `
        );

    }

    catch (error) {

        setAdvancedMessage(
            "interventionResult",
            esc(error.message)
        );

    }
}


/* ============================================================
   DEPENDENCY ANALYSIS
   ============================================================ */

async function runDependencyAnalysis() {

    if (!currentData.length) {
        return;
    }


    setAdvancedMessage(
        "dependencyResult",
        "Analyzing project dependencies..."
    );


    try {

        const result =
            await postAdvanced(
                "/api/advanced/dependencies",
                {
                    projects:
                        currentData
                }
            );


        const dependencies =
            result.dependencies || [];


        if (!dependencies.length) {

            setAdvancedMessage(
                "dependencyResult",

                "No dependency was identified among the analyzed projects based on their locations and infrastructure types."
            );

            return;
        }


        const list =
            dependencies
                .map(
                    item => `

                        <li>

                            <strong>
                                ${esc(item.before)}
                            </strong>

                            →

                            <strong>
                                ${esc(item.after)}
                            </strong>

                            <br>

                            <small>
                                ${esc(item.reason)}
                            </small>

                        </li>

                    `
                )
                .join("");


        setAdvancedMessage(
            "dependencyResult",

            `

            <strong>
                Recommended project sequence:
            </strong>

            <ul class="advanced-list">

                ${list}

            </ul>

            `
        );

    }

    catch (error) {

        setAdvancedMessage(
            "dependencyResult",
            esc(error.message)
        );

    }
}


/* ============================================================
   DISPLAY ALL RESULTS
   ============================================================ */

function displayResults() {

    updateProjectInformation();

    displayPrediction();

    displayRisk();

    displayPriority();

    displayConsequence();

    displayDashboard();

    displayRanking();

    displayAdvancedDecisionIntelligence();
}


/* ============================================================
   INITIALIZATION
   ============================================================ */

document.addEventListener(
    "DOMContentLoaded",
    function() {

        const form =
            $("infraForm");


        if (form) {

            form.addEventListener(
                "submit",
                function(event) {

                    event.preventDefault();

                    addProject();

                }
            );

        }


        const status =
            $("status");


        if (status) {

            status.addEventListener(
                "change",
                updateNewProjectFields
            );

            updateNewProjectFields();

        }


        displayProjectList();

        updateAnalysisButton();

        showPage(
            "dataPage"
        );

    }
);
