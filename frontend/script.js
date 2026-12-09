const contentType = document.getElementById("contentType");
const platform = document.getElementById("platform");
const urlInput = document.getElementById("url");
const newsText = document.getElementById("newsText");
const verifyBtn = document.getElementById("verifyBtn");
const predictBtn = document.getElementById("predictBtn");
const result = document.getElementById("result");


contentType.addEventListener("change", function () {

    if (contentType.value === "news") {

        platform.innerHTML = `
            <option value="website">News Website</option>
        `;

    } else {

        platform.innerHTML = `
            <option value="youtube">YouTube</option>
            <option value="facebook">Facebook</option>
            <option value="instagram">Instagram</option>
            <option value="x">X (Twitter)</option>
        `;

    }

});


function isValidURL(value) {

    try {

        const parsedURL = new URL(value);

        return (
            parsedURL.protocol === "http:" ||
            parsedURL.protocol === "https:"
        );

    } catch {

        return false;

    }

}


function buildProofHTML(data, isReal) {

    const debunking = data.evidence_comparison?.debunking_evidence || [];
    const showDebunk = !isReal && debunking.length > 0;

    if (!isReal && !showDebunk) {
        return "";
    }

    const supporting = showDebunk
        ? debunking
        : (data.evidence_comparison?.supporting_evidence || []);

    if (!supporting.length) {
        return `
            <div style="margin-top:15px; padding-top:12px; border-top:1px solid rgba(0,0,0,0.12);">
                <p><b>Published Proof Links:</b> Live source list unavailable.</p>
            </div>
        `;
    }

    const itemsHTML = supporting.map((item) => {

        const title = escapeHTML(item.title || "News Article");
        const source = escapeHTML(item.source || item.source_domain || "Source");
        const sim = escapeHTML(item.similarity ?? "");
        const dateStatus = escapeHTML(item.date_status || "");
        const rawUrl = item.url || item.source_url || "";
        const safeUrl = isValidURL(rawUrl) ? escapeHTML(rawUrl) : "";

        const linkHTML = safeUrl
            ? `<a href="${safeUrl}" target="_blank" rel="noopener noreferrer" style="color:#0f5132; font-weight:bold; text-decoration:underline;">Open Article Link</a>`
            : `<span>Link not available</span>`;

        return `
            <li style="margin-bottom:10px; line-height:1.45;">
                <div><b>${source}</b> ${sim !== "" ? `(${sim}% match)` : ""} ${dateStatus ? `• ${dateStatus}` : ""}</div>
                <div>${title}</div>
                <div>${linkHTML}</div>
            </li>
        `;

    }).join("");

    return `
        <div style="margin-top:16px; padding-top:14px; border-top:1px solid rgba(21,128,61,0.35);">
            <h4 style="margin-bottom:8px;">${showDebunk ? "Fact-Checks Debunking This Claim:" : "Published Proof Articles:"}</h4>
            <ul style="padding-left:18px; margin:0;">
                ${itemsHTML}
            </ul>
        </div>
    `;

}


async function predictNewsText() {

    const text = newsText.value.trim();

    result.innerHTML = "";

    if (!text) {

        result.innerHTML = `
            <p class="error">
                Please enter a news headline or article text.
            </p>
        `;

        return;

    }

    predictBtn.disabled = true;
    predictBtn.innerText = "Analyzing News...";

    result.innerHTML = `
        <p>Checking news & searching live sources...</p>
    `;

    try {

        const response = await fetch("/api/predict-text", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                text: text
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Prediction failed");
        }

        const prediction = data.result || "Unknown";
        const isReal = prediction.toLowerCase().includes("real");

        let resultColor = "#fef3c7";
        let textColor = "#92400e";

        if (isReal) {
            resultColor = "#dcfce7";
            textColor = "#15803d";
        } else if (prediction.toLowerCase().includes("fake")) {
            resultColor = "#fee2e2";
            textColor = "#b91c1c";
        }

        const proofHTML = buildProofHTML(data, isReal);

        result.innerHTML = `
            <div style="
                background:${resultColor};
                color:${textColor};
                padding:20px;
                border-radius:10px;
                margin-top:20px;
            ">

                <h3>Verification Result</h3>

                <h2>${escapeHTML(prediction)}</h2>

                ${data.decision_basis ? `<p><b>Basis:</b> ${escapeHTML(data.decision_basis)}</p>` : ""}
                ${data.confidence_note ? `<p>${escapeHTML(data.confidence_note)}</p>` : ""}

                ${proofHTML}

            </div>
        `;

    } catch (error) {

        result.innerHTML = `
            <p class="error">
                Error: ${escapeHTML(error.message)}
            </p>
        `;

    } finally {

        predictBtn.disabled = false;
        predictBtn.innerText = "Predict News Text";

    }

}


async function verifyContent() {

    const type = contentType.value;
    const selectedPlatform = platform.value;
    const url = urlInput.value.trim();

    result.innerHTML = "";

    if (!url) {

        result.innerHTML = `
            <p class="error">
                Please enter a URL.
            </p>
        `;

        return;

    }

    if (!isValidURL(url)) {

        result.innerHTML = `
            <p class="error">
                Please enter a valid HTTP or HTTPS URL.
            </p>
        `;

        return;

    }

    verifyBtn.disabled = true;
    verifyBtn.innerText = "Sending URL...";

    result.innerHTML = `
        <p>Connecting to Flask Backend...</p>
    `;

    try {

        const response = await fetch("/api/verify", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                type: type,
                platform: selectedPlatform,
                url: url
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "URL submission failed");
        }

        const statusText = data.result || data.status || "Processed";
        const isReal = String(statusText).toLowerCase().includes("real");

        let boxBg = "#e0f2fe";
        let boxColor = "#075985";

        if (isReal) {
            boxBg = "#dcfce7";
            boxColor = "#15803d";
        } else if (String(statusText).toLowerCase().includes("fake")) {
            boxBg = "#fee2e2";
            boxColor = "#b91c1c";
        }

        const proofHTML = buildProofHTML(data, isReal);

        result.innerHTML = `
            <div style="
                background:${boxBg};
                color:${boxColor};
                padding:20px;
                border-radius:10px;
                margin-top:20px;
            ">

                <h3>URL Verification Result</h3>

                ${data.title ? `<p><b>Headline:</b> ${escapeHTML(data.title)}</p>` : ""}

                <p>
                    <b>Content Type:</b> ${escapeHTML(data.content_type ?? type)}
                </p>

                <p>
                    <b>Platform:</b> ${escapeHTML(data.platform ?? selectedPlatform)}
                </p>

                <p>
                    <b>Status:</b> ${escapeHTML(statusText)}
                </p>

                ${data.decision_basis ? `<p><b>Basis:</b> ${escapeHTML(data.decision_basis)}</p>` : ""}

                ${proofHTML}

            </div>
        `;

    } catch (error) {

        result.innerHTML = `
            <p class="error">
                Connection Error:
                ${escapeHTML(error.message)}
            </p>
        `;

    } finally {

        verifyBtn.disabled = false;
        verifyBtn.innerText = "Submit URL";

    }

}


function escapeHTML(value) {

    return String(value).replace(
        /[&<>"']/g,
        function (character) {

            const entities = {

                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#039;"

            };

            return entities[character];

        }
    );

}


console.log(
    "TruthCheck AI Frontend Loaded Successfully!"
);