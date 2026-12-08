const receipt = document.querySelector("#receipt");
const title = document.querySelector("#receipt-title");
const details = document.querySelector("#receipt-details");
const requestId = document.querySelector("#request-id");

function show(message, record) {
  receipt.hidden = false;
  title.textContent = message;
  details.replaceChildren();
  if (record) {
    for (const [label, value] of Object.entries({
      "Request ID": record.id, Status: record.status, Category: record.category, Subject: record.subject
    })) {
      const line = document.createElement("p");
      line.textContent = label + ": " + value;
      details.append(line);
    }
  }
}

async function send(form, url, options, message) {
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    const response = await fetch(url, options);
    const record = await response.json();
    if (!response.ok) throw new Error(record.error || "The request failed.");
    requestId.value = record.id;
    show(message, record);
  } catch (error) {
    show("Request could not be completed");
    details.textContent = error instanceof SyntaxError ? "The service is temporarily unavailable." : error.message;
  } finally {
    button.disabled = false;
  }
}

document.querySelector("#create").addEventListener("submit", (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const body = JSON.stringify(Object.fromEntries(new FormData(form)));
  send(form, "/api/requests", {
    method: "POST", headers: {"Content-Type": "application/json"}, body
  }, "Request submitted");
});

document.querySelector("#lookup").addEventListener("submit", (event) => {
  event.preventDefault();
  send(event.currentTarget, "/api/requests/" + encodeURIComponent(requestId.value.trim()), {}, "Request status");
});
