
// Get HTML Elements

const contentType = document.getElementById("contentType");

const platform = document.getElementById("platform");

const urlInput = document.getElementById("url");

const newsText = document.getElementById("newsText");

const verifyBtn = document.getElementById("verifyBtn");

const predictBtn = document.getElementById("predictBtn");

const result = document.getElementById("result");


// -------------------------------------
// 1. Change Platform Options
// -------------------------------------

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


// -------------------------------------
// 2. Validate URL
// -------------------------------------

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


// -------------------------------------
// 3. Predict News Using ML Model
// -------------------------------------

async function predictNewsText() {

    const text = newsText.value.trim();

    result.innerHTML = "";

    if (!text) {

       
result.innerHTML = `
    <div style="
        background:#e0f2fe;
        padding:20px;
        border-radius:10px;
        margin-top:20px;
        color:#1e293b;
    ">

        <h3>AI Prediction Result</h3>

        <h2>${escapeHTML(data.result)}</h2>

        <p>
            <b>Model Used:</b>
            ${escapeHTML(data.model_used)}
        </p>

        <p>
            <b>Words Analyzed:</b>
            ${data.word_count}
        </p>

        <h4>Model Probabilities</h4>

        <p>
            Fake: ${
                (data.probabilities["0"] * 100).toFixed(2)
            }%
        </p>

        <p>
            Real: ${
                (data.probabilities["1"] * 100).toFixed(2)
            }%
        </p>

        <p>
            <small>
                This is an ML classification, not independent
                verification of the news.
            </small>
        </p>

    </div>
`;

    }


    predictBtn.disabled = true;

    predictBtn.innerText = "Analyzing News...";


    result.innerHTML = `
        <p>Connecting to Machine Learning Model...</p>
    `;


    try {

        const response = await fetch(
            "http://127.0.0.1:5000/api/predict-text",
            {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    text: text

                })

            }
        );


        const data = await response.json();


        if (!response.ok) {

            throw new Error(
                data.error || "Prediction failed"
            );

        }


        // Display prediction

        const prediction = data.result;

        let resultColor = "#fef3c7";

        let textColor = "#92400e";


        if (prediction === "Fake News") {

            resultColor = "#fee2e2";

            textColor = "#b91c1c";

        }

        else if (prediction === "Real News") {

            resultColor = "#dcfce7";

            textColor = "#15803d";

        }


        result.innerHTML = `

            <div style="
                background:${resultColor};
                color:${textColor};
                padding:20px;
                border-radius:10px;
                margin-top:20px;
            ">

                <h3>ML Prediction Result</h3>

                <h2>${escapeHTML(prediction)}</h2>

                <p>
                    Model Label:
                    ${escapeHTML(data.model_label)}
                </p>

                <p>
                    This result is based on the trained
                    Machine Learning model.
                </p>

                <p>
                    It is a prediction, not independent
                    verification of the news.
                </p>

            </div>

        `;

    }

    catch (error) {

        result.innerHTML = `

            <p class="error">
                Error: ${escapeHTML(error.message)}
            </p>

        `;

    }

    finally {

        predictBtn.disabled = false;

        predictBtn.innerText = "Predict News Text";

    }

}


// -------------------------------------
// 4. Submit News or Video URL
// -------------------------------------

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

        const response = await fetch(
            "http://127.0.0.1:5000/api/verify",
            {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    type: type,

                    platform: selectedPlatform,

                    url: url

                })

            }
        );


        const data = await response.json();


        if (!response.ok) {

            throw new Error(
                data.error || "URL submission failed"
            );

        }


        result.innerHTML = `

            <div style="
                background:#e0f2fe;
                color:#075985;
                padding:20px;
                border-radius:10px;
                margin-top:20px;
            ">

                <h3>URL Received Successfully!</h3>

                <p>
                    <b>Content Type:</b>
                    ${escapeHTML(data.content_type)}
                </p>

                <p>
                    <b>Platform:</b>
                    ${escapeHTML(data.platform)}
                </p>

                <p>
                    <b>Status:</b>
                    ${escapeHTML(data.verification)}
                </p>

                <p>
                    URL has been received by the backend.
                </p>

            </div>

        `;

    }

    catch (error) {

        result.innerHTML = `

            <p class="error">
                Connection Error:
                ${escapeHTML(error.message)}
            </p>

        `;

    }

    finally {

        verifyBtn.disabled = false;

        verifyBtn.innerText = "Submit URL";

    }

}


// -------------------------------------
// 5. Safely Display Text
// -------------------------------------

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


// -------------------------------------
// 6. Initial Message
// -------------------------------------

console.log(
    "TruthCheck AI Frontend Loaded Successfully!"
);
