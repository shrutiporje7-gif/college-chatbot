async function sendMessage() {
    let input = document.getElementById("message");
    let msg = input.value.trim();

    if (!msg) return;

    let chatBox = document.getElementById("chat-box");

    // User message
    chatBox.innerHTML += `
        <div class="message user">${msg}</div>
    `;

    input.value = "";

    // Bot typing animation
    let typing = document.createElement("div");
    typing.className = "message bot";
    typing.innerHTML = "Typing...";
    chatBox.appendChild(typing);

    chatBox.scrollTop = chatBox.scrollHeight;

    let res = await fetch("/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ message: msg })
    });

    let data = await res.json();

    typing.remove();

    // Bot response
    chatBox.innerHTML += `
        <div class="message bot">${data.response.replace(/\n/g, "<br>")}</div>
    `;

    chatBox.scrollTop = chatBox.scrollHeight;
}

// Enter key support
document.getElementById("message").addEventListener("keypress", function(e) {
    if (e.key === "Enter") {
        sendMessage();
    }
});