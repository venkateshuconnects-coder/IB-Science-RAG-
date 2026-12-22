const form = document.querySelector("#question-form");
const questionInput = document.querySelector("#question");
const askButton = document.querySelector("#ask-button");
const buttonLabel = document.querySelector(".button-label");
const results = document.querySelector("#results");
const errorMessage = document.querySelector("#error-message");
const downloadButton = document.querySelector("#download-button");
const sourceList = document.querySelector("#source-list");
const connectionStatus = document.querySelector("#connection-status");
const statusDot = document.querySelector(".status-dot");
let latestResult = null;

async function checkServerHealth() {
  try {
    const response = await fetch("/health");
    if (!response.ok) throw new Error("Server is unavailable");
    connectionStatus.textContent = "Your study library is ready";
    statusDot.classList.remove("offline");
  } catch {
    connectionStatus.textContent = "RAG server offline — start it with python main.py --serve";
    statusDot.classList.add("offline");
  }
}

function showError(message) {
  errorMessage.textContent = message;
  errorMessage.hidden = false;
}

function renderInlineMarkdown(text) {
  return text
    .replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character])
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}

function renderMarkdown(text) {
  return text.trim().split(/\n\s*\n/).map((block) => {
    const lines = block.split("\n");
    const heading = lines[0].match(/^(#{1,3})\s+(.+)$/);
    if (heading) {
      const level = heading[1].length;
      return `<h${level}>${renderInlineMarkdown(heading[2])}</h${level}>`;
    }

    if (lines.every((line) => /^\s*[-*]\s+/.test(line))) {
      const items = lines.map((line) =>
        `<li>${renderInlineMarkdown(line.replace(/^\s*[-*]\s+/, ""))}</li>`,
      ).join("");
      return `<ul>${items}</ul>`;
    }

    return `<p>${lines.map(renderInlineMarkdown).join("<br>")}</p>`;
  }).join("");
}

function createSourceCard(source) {
  const card = document.createElement("article");
  card.className = "source-card";

  const meta = document.createElement("div");
  meta.className = "source-meta";

  const filename = document.createElement("span");
  filename.className = "source-name";
  filename.textContent = source.filename;
  meta.append(filename);

  for (const label of [`Page ${source.page}`, source.theme]) {
    const tag = document.createElement("span");
    tag.className = "source-tag";
    tag.textContent = label;
    meta.append(tag);
  }

  const excerpt = document.createElement("p");
  excerpt.className = "source-excerpt";
  excerpt.textContent = source.text;
  card.append(meta, excerpt);
  return card;
}

function renderResult(result) {
  document.querySelector("#question-echo").textContent = result.question;
  document.querySelector("#answer-text").innerHTML = renderMarkdown(result.answer);
  document.querySelector("#source-count").textContent = `(${result.sources.length})`;
  sourceList.replaceChildren(...result.sources.map(createSourceCard));
  results.hidden = false;
  downloadButton.disabled = false;
  latestResult = result;
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = questionInput.value.trim();
  if (!query) return;

  errorMessage.hidden = true;
  results.hidden = true;
  askButton.disabled = true;
  buttonLabel.textContent = "Finding an answer…";
  downloadButton.disabled = true;

  try {
    const response = await fetch("/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        k: Number(document.querySelector("#result-count").value),
      }),
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || "The request could not be completed.");
    }
    renderResult(payload);
  } catch (error) {
    showError(error.message || "Could not connect to the RAG server. Check that it is running and try again.");
  } finally {
    askButton.disabled = false;
    buttonLabel.textContent = "Ask question";
  }
});

document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => {
    questionInput.value = button.textContent;
    questionInput.focus();
  });
});

downloadButton.addEventListener("click", async () => {
  if (!latestResult) return;
  errorMessage.hidden = true;
  downloadButton.disabled = true;

  try {
    const response = await fetch("/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(latestResult),
    });
    if (!response.ok) {
      const payload = await response.json();
      throw new Error(payload.detail || "Could not create the Word document.");
    }

    const file = await response.blob();
    const objectUrl = URL.createObjectURL(file);
    const anchor = document.createElement("a");
    anchor.href = objectUrl;
    anchor.download = "ib-science-rag-answer.docx";
    anchor.click();
    URL.revokeObjectURL(objectUrl);
  } catch (error) {
    showError(error.message || "Could not download the answer. Please try again.");
  } finally {
    downloadButton.disabled = false;
  }
});

checkServerHealth();
