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

function element(tag, className, text) {
  const node = document.createElement(tag);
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
  $("message").textContent = `Deleted: ${title}`;
  render();
}

async function removeAll(count) {
  const sure = await confirmDelete("Delete all tasks",
    `Are you sure you want to permanently delete all tasks (${count})? This action cannot be undone.`);
  if (!sure) return;
  await pywebview.api.delete_all();
  $("message").textContent = "All tasks deleted.";
  render();
}

async function render() {
  const tasks = await pywebview.api.get_tasks();
  list.replaceChildren();

  for (const [id, title, done, due] of tasks) {
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = Boolean(done);
    box.setAttribute("aria-label", `Complete ${title}`);
    box.onchange = async () => {
      await pywebview.api.set_done(id, box.checked);
      render();
    };

    const remove = element("button", "delete", "Delete");
    remove.onclick = () => removeTask(id, title);

    const item = document.createElement("li");
    item.append(box, element("span", "title", title), element("span", "due", due || ""), remove);
    list.append(item);
  }
}

async function runCommand() {
  const text = $("command").value.trim();
  if (!text || $("run").disabled) return;

  $("run").disabled = true;
  $("message").textContent = "Thinking...";

  const result = await pywebview.api.command(text);
  $("message").textContent = result.message;
  if (!result.keep) $("command").value = "";
  $("run").disabled = false;

  if (result.confirm_id) await removeTask(result.confirm_id, result.title);
  if (result.confirm_all) await removeAll(result.confirm_all);
  render();
}

async function checkReminders() {
  const tasks = await pywebview.api.get_tasks();

  for (const [id, title, done, due] of tasks) {
    if (done || !due || due.length < 16 || reminded.has(id)) continue;

    const late = Date.now() - new Date(due.replace(" ", "T"));
    if (late >= 0 && late < 5 * 60 * 1000) {
      reminded.add(id);
      $("reminder").textContent = `Reminder: ${title} (${due.slice(11)})`;
      $("reminder").hidden = false;
    }
  }
}

$("run").onclick = runCommand;
$("command").onkeydown = (event) => { if (event.key === "Enter") runCommand(); };
$("reminder").onclick = () => { $("reminder").hidden = true; };

window.addEventListener("pywebviewready", () => {
  render();
  $("command").focus();
  setInterval(checkReminders, 15000);
});
