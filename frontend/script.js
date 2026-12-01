const questionInput = document.getElementById("questionInput");
const askButton = document.getElementById("askButton");
const clearButton = document.getElementById("clearButton");
const chatMessages = document.getElementById("chatMessages");


function addMessage(sender, message, sources = []) {

    const messageDiv = document.createElement("div");

    messageDiv.classList.add(
        "message",
        sender
    );


    const avatar = document.createElement("div");

    avatar.classList.add("avatar");

    avatar.textContent =
        sender === "user" ? "You" : "AI";


    const content = document.createElement("div");

    content.classList.add("message-content");


    const name = document.createElement("div");

    name.classList.add("message-name");

    name.textContent =
        sender === "user"
            ? "You"
            : "AI Assistant";


    const text = document.createElement("div");

    text.classList.add("message-text");

    text.textContent = message;


    content.appendChild(name);
    content.appendChild(text);

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);

    chatMessages.appendChild(messageDiv);


    // Sources
    if (sources.length > 0) {

        const sourceBox = document.createElement("div");

        sourceBox.classList.add("sources");

        const title = document.createElement("div");

        title.classList.add("sources-title");

        title.textContent = "📚 Sources";

        sourceBox.appendChild(title);


        sources.forEach(source => {

            const item = document.createElement("div");

            item.classList.add("source-item");

            item.textContent = "• " + source;

            sourceBox.appendChild(item);

        });


        content.appendChild(sourceBox);
    }


    chatMessages.scrollTop =
        chatMessages.scrollHeight;
}


function showThinking() {

    const thinking = document.createElement("div");

    thinking.id = "thinkingMessage";

    thinking.classList.add(
        "message",
        "assistant"
    );


    thinking.innerHTML = `
        <div class="avatar">AI</div>

        <div class="message-content">

            <div class="message-name">
                AI Assistant
            </div>

            <div class="message-text thinking">

                <span></span>
                <span></span>
                <span></span>

            </div>

        </div>
    `;


    chatMessages.appendChild(thinking);

    chatMessages.scrollTop =
        chatMessages.scrollHeight;
}


function removeThinking() {

    const thinking =
        document.getElementById(
            "thinkingMessage"
        );

    if (thinking) {
        thinking.remove();
    }
}


async function askQuestion() {
    if (askButton.disabled) {
        return;
    }

    const question = questionInput.value.trim();

    if (!question) {
        return;
    }

    addMessage("user", question);
    questionInput.value = "";
    askButton.disabled = true;
    askButton.textContent = "Thinking...";
    showThinking();

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                question: question,
            }),
        });

        if (!response.ok) {
            let detail = `Server error: ${response.status}`;
            try {
                const errData = await response.json();
                if (errData && errData.detail) {
                    detail = errData.detail;
                }
            } catch (_) {
                // Ignore non-JSON error responses
            }
            throw new Error(detail);
        }

        const data = await response.json();
        removeThinking();
        addMessage("assistant", data.answer, data.sources || []);
    } catch (error) {
        console.error(error);
        removeThinking();
        addMessage(
            "assistant",
            error.message || "Sorry, I could not connect to the AI server."
        );
    } finally {
        askButton.disabled = false;
        askButton.textContent = "Ask AI";
        questionInput.focus();
    }
}


// Ask button
askButton.addEventListener(
    "click",
    askQuestion
);


// Enter key
questionInput.addEventListener(
    "keydown",
    function(event) {

        if (event.key === "Enter") {
            askQuestion();
        }

    }
);


// Clear chat
clearButton.addEventListener(
    "click",
    function() {

        chatMessages.innerHTML = "";

        addMessage(
            "assistant",
            "Hello! 👋\n\nI'm your AI Document Assistant. Ask me anything about the company documents."
        );

    }
);