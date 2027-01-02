const $ = (id) => document.getElementById(id);
const list = $("tasks");
const reminded = new Set();
const pages = document.querySelectorAll("nav button");

for (const button of pages) {
  button.onclick = () => {
    for (const other of pages) {
      const active = other === button;
      $(`${other.dataset.page}-page`).hidden = !active;
      if (active) other.setAttribute("aria-current", "page");
      else other.removeAttribute("aria-current");
    }
  };
}

$("today").textContent = new Date().toLocaleDateString("en-GB", {
  weekday: "long", day: "numeric", month: "long",
});

let toastTimer;

function notify(text, stay = false) {
  const toast = $("toast");
  toast.dir = "auto";
  clearTimeout(toastTimer);
  toast.textContent = text || "";
  toast.hidden = !text;
  if (text && !stay) {
    toastTimer = setTimeout(() => { toast.hidden = true; }, 4000);
  }
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  node.dir = "auto"; // Urdu reads right to left
  node.className = className;
  node.textContent = text;
  return node;
}

function confirmDelete(heading, text) {
  const dialog = $("confirm");
  dialog.querySelector("h2").textContent = heading;
  $("confirm-text").textContent = text;
  dialog.returnValue = "";
  dialog.showModal();

  return new Promise((resolve) => {
    dialog.onclose = () => resolve(dialog.returnValue === "delete");
  });
}

async function removeTask(id, title) {
  const sure = await confirmDelete("Delete task",
    `Are you sure you want to permanently delete “${title}”? This action cannot be undone.`);
  if (!sure) return;
  await pywebview.api.delete_task(id);
  notify(`Deleted: ${title}`);
  render();
}

async function removeAll(count) {
  const sure = await confirmDelete("Delete all tasks",
    `Are you sure you want to permanently delete all tasks (${count})? This action cannot be undone.`);
  if (!sure) return;
  await pywebview.api.delete_all();
  notify("All tasks deleted.");
  render();
}

function editTask(id, title, due) {
  const dialog = $("edit");
  const [date = "", time = ""] = (due || "").split(" ");
  $("edit-title").value = title;
  $("edit-date").value = date;
  $("edit-time").value = time;
  dialog.returnValue = "";
  dialog.showModal();

  dialog.onclose = async () => {
    if (dialog.returnValue !== "save") return;
    const result = await pywebview.api.update_task(
      id, $("edit-title").value, $("edit-date").value, $("edit-time").value);
    notify(result.message);
    reminded.delete(id);
    snoozed.delete(id);
    render();
  };
}

let activeFilter = "all";

function isVisible([id, title, done, due]) {
  const query = $("search").value.trim().toLowerCase();
  if (query && !title.toLowerCase().includes(query)) return false;

  const today = new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD
  const day = (due || "").slice(0, 10);

  if (activeFilter === "today") return !done && day === today;
  if (activeFilter === "upcoming") return !done && day > today;
  if (activeFilter === "done") return Boolean(done);
  return true;
}

for (const button of document.querySelectorAll("#filters button")) {
  button.onclick = () => {
    activeFilter = button.dataset.filter;
    for (const other of document.querySelectorAll("#filters button")) {
      other.setAttribute("aria-pressed", String(other === button));
    }
    render();
  };
}

$("search").oninput = () => render();

async function removeMany(ids, titles) {
  if (ids.length === 1) return removeTask(ids[0], titles[0]);

  const names = titles.slice(0, 5).map((t) => `“${t}”`).join(", ");
  const more = titles.length > 5 ? ` and ${titles.length - 5} more` : "";
  const sure = await confirmDelete(`Delete ${ids.length} tasks`,
    `Are you sure you want to permanently delete ${names}${more}? This action cannot be undone.`);
  if (!sure) return;

  await pywebview.api.delete_tasks(ids);
  notify(`Deleted ${ids.length} tasks.`);
  render();
}

let timeFormat = "12";

// "18:00" -> "6:00 PM" when 12-hour is chosen
function formatTime(time) {
  if (!time || timeFormat === "24") return time;
  const [hour, minute] = time.split(":").map(Number);
  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${hour < 12 ? "AM" : "PM"}`;
}

function formatDue(due) {
  if (!due) return "";
  const [date, time] = due.split(" ");
  return time ? `${date}, ${formatTime(time)}` : date;
}

async function render() {
  const tasks = await pywebview.api.get_tasks();
  list.replaceChildren();
  syncReminder(tasks);

  // Message shown when the list is empty
  const query = $("search").value.trim();
  const emptyView = {
    today: "Nothing due today.\nEnjoy the breathing room.",
    upcoming: "Nothing coming up.\nPlan something with a date.",
    done: "Nothing completed yet.\nTick off your first task.",
  };

  if (!tasks.length) {
    list.dataset.empty = "A clear list. A rare sight.\nType your next move above.";
  } else if (query) {
    list.dataset.empty = `No results for “${query}”.\nCheck the spelling or try a shorter word.`;
  } else {
    list.dataset.empty = emptyView[activeFilter] || "";
  }

  for (const [id, title, done, due] of tasks.filter(isVisible)) {
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = Boolean(done);
    box.setAttribute("aria-label", `Complete ${title}`);
    box.onchange = async () => {
      await pywebview.api.set_done(id, box.checked);
      notify(box.checked ? `Completed: ${title}` : `Reopened: ${title}`);
      render();
    };

    const remove = element("button", "delete", "Delete");
    remove.onclick = () => removeTask(id, title);

    const edit = document.createElement("button");
    edit.className = "delete";
    edit.textContent = "Edit";
    edit.onclick = () => editTask(id, title, due);

    const item = document.createElement("li");
    item.append(box, element("span", "title", title), element("span", "due", formatDue(due)), edit, remove);
    list.append(item);
  }
}

// Show the AI's question and return the answer, or "" if cancelled
function askQuestion(question, options) {
  const dialog = $("ask");
  $("ask-question").textContent = question;
  $("ask-text").value = "";

  $("ask-options").replaceChildren(...options.map((option) => {
    const button = element("button", "", option);
    button.type = "button";
    button.onclick = () => {
      $("ask-text").value = option;
      dialog.close("send");
    };
    return button;
  }));

  dialog.returnValue = "";
  dialog.showModal();

  return new Promise((resolve) => {
    dialog.onclose = () => resolve(dialog.returnValue === "send" ? $("ask-text").value.trim() : "");
  });
}

$("ask-text").onkeydown = (event) => {
  if (event.key === "Enter") {
    event.preventDefault(); // Enter would otherwise press Cancel
    $("ask").close("send");
  }
};

async function runCommand() {
  const text = $("command").value.trim();
  if (!text || $("run").disabled) return;

  $("run").disabled = true;
  notify("Thinking…", true);

  let result = await pywebview.api.command(text);

  // The AI may ask up to two questions before acting
  for (let round = 0; result.question && round < 2; round++) {
    notify("");
    const answer = await askQuestion(result.question, result.options);
    if (!answer) break;
    notify("Thinking…", true);
    result = await pywebview.api.answer(result.original, result.question, answer);
  }
  notify(result.message);
  if (!result.keep) $("command").value = "";
  $("run").disabled = false;

  if (result.confirm_id) await removeTask(result.confirm_id, result.title);
  if (result.confirm_ids) await removeMany(result.confirm_ids, result.titles);
  if (result.confirm_all) await removeAll(result.confirm_all);
  render();
}

const snoozed = new Map(); // task id -> time to remind again
let current = null;         // task shown on the reminder card

function hideReminder() {
  current = null;
  $("reminder").hidden = true;
}

// Close the card if its task was deleted, completed or given a new time
function syncReminder(tasks) {
  if (!current) return;
  const task = tasks.find(([id]) => id === current.id);
  if (!task || task[2] || task[3] !== current.due) hideReminder();
}

async function checkReminders() {
  const tasks = await pywebview.api.get_tasks();
  syncReminder(tasks);
  if (current) return; // one reminder at a time

  for (const [id, title, done, due] of tasks) {
    if (done || !due || due.length < 16) continue;

    if (snoozed.has(id)) {
      if (Date.now() < snoozed.get(id)) continue;
      snoozed.delete(id);
    } else {
      const late = Date.now() - new Date(due.replace(" ", "T"));
      if (reminded.has(id) || late < 0 || late > 60 * 60 * 1000) continue;
    }

    reminded.add(id);
    current = { id, title, due };
    $("reminder-title").textContent = title;
    $("reminder-title").dir = "auto";
    $("reminder-time").textContent = formatTime(due.slice(11));
    $("reminder").hidden = false;
    return;
  }
}

for (const button of document.querySelectorAll("[data-snooze]")) {
  button.onclick = () => {
    const minutes = Number(button.dataset.snooze);
    snoozed.set(current.id, Date.now() + minutes * 60 * 1000);
    hideReminder();
    notify(`I will remind you again in ${minutes} min.`);
  };
}

$("reminder-done").onclick = async () => {
  const { id, title } = current;
  hideReminder();
  await pywebview.api.set_done(id, true);
  notify(`Completed: ${title}`);
  render();
};

$("run").onclick = runCommand;
$("command").onkeydown = (event) => { if (event.key === "Enter") runCommand(); };

$("language").onchange = async () => {
  await pywebview.api.set_language($("language").value);
  notify(`Task language: ${$("language").selectedOptions[0].text}`);
};

$("time-format").onchange = async () => {
  timeFormat = $("time-format").value;
  await pywebview.api.set_time_format(timeFormat);
  notify(`Time format: ${timeFormat}-hour`);
  if (current) $("reminder-time").textContent = formatTime(current.due.slice(11));
  render();
};

window.addEventListener("pywebviewready", async () => {
  timeFormat = await pywebview.api.get_time_format();
  $("time-format").value = timeFormat;
  $("language").value = await pywebview.api.get_language();
  render();
  $("command").focus();
  setInterval(checkReminders, 5000);
});